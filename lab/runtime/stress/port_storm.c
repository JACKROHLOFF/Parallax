// Mach messages between many threads: requests and replies over ports that are made and destroyed, out-of-line memory and ports,
// port sets, notices of dead names. Every request gets its own answer once, in order for each sender; no port name is left over.
#include "watch.h"
#include <mach/mach.h>
#include <mach/notify.h>
#define SERVERS 3
#define CLIENTS 6
struct ask { mach_msg_header_t h; mach_msg_body_t b; mach_msg_ool_descriptor_t mem; mach_msg_ool_ports_descriptor_t ports; unsigned from, turn, size, key; };
struct plain { mach_msg_header_t h; unsigned from, turn, sum, key; };
union any { struct ask a; struct plain p; mach_dead_name_notification_t d; char room[512]; };
static mach_port_t set, door[SERVERS]; static double until; static atomic_ulong asked, answered, moved, dead, refused, bytes; static atomic_int over;
static unsigned mix(unsigned x) { x ^= x >> 16; x *= 0x45d9f3b; x ^= x >> 16; return x; }
static void ok(const char *what, kern_return_t r) { if (r) WRONG(what, "0x%x %s", r, mach_error_string(r)); }
static unsigned names(void) { mach_port_name_array_t n; mach_port_type_array_t t; mach_msg_type_number_t c = 0, d = 0; kern_return_t r = mach_port_names(mach_task_self(), &n, &c, &t, &d); ok("mach_port_names", r); if (r) return 0; vm_deallocate(mach_task_self(), (vm_address_t)n, c * sizeof *n); vm_deallocate(mach_task_self(), (vm_address_t)t, d * sizeof *t); return c; }
static void *server(void *_) {
    int s = sit("serve");
    for (;;) {
        union any m; kern_return_t r = mach_msg(&m.a.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, set, 500, MACH_PORT_NULL); atomic_fetch_add(&seat[s].pulse, 1);
        if (r == MACH_RCV_TIMED_OUT) { if (over) break; continue; } if (r) { WRONG("server-receive", "0x%x", r); continue; }
        if (m.a.h.msgh_id != 100) { WRONG("server-message", "id %d", m.a.h.msgh_id); mach_msg_destroy(&m.a.h); continue; }
        unsigned sum = 0, *w = m.a.mem.address; unsigned n = m.a.mem.size / 4; if (m.a.mem.size != m.a.size) WRONG("ool-size", "%u for %u", m.a.mem.size, m.a.size);
        for (unsigned i = 0; i < n; i++) { if (w[i] != mix(m.a.key + i)) { WRONG("ool-data", "word %u of %u: 0x%x for 0x%x", i, n, w[i], mix(m.a.key + i)); break; } sum += w[i]; }
        // each port that came is used once and let go
        mach_port_t *p = m.a.ports.address; if (m.a.ports.count != 3) WRONG("ool-ports", "%u", m.a.ports.count);
        for (unsigned i = 0; i < m.a.ports.count; i++) { struct plain o = {{MACH_MSGH_BITS(MACH_MSG_TYPE_MOVE_SEND, 0), sizeof o, p[i], 0, 0, 300}, m.a.from, m.a.turn, i, m.a.key}; ok("send-to-a-port-that-came", mach_msg(&o.h, MACH_SEND_MSG, sizeof o, 0, 0, 0, 0)); moved++; }
        struct plain o = {{MACH_MSGH_BITS(MACH_MSGH_BITS_REMOTE(m.a.h.msgh_bits), 0), sizeof o, m.a.h.msgh_remote_port, 0, 0, 200}, m.a.from, m.a.turn, sum, m.a.key};
        r = mach_msg(&o.h, MACH_SEND_MSG, sizeof o, 0, 0, 0, 0); if (r) WRONG("reply", "0x%x", r); else answered++;
        if (m.a.mem.size) vm_deallocate(mach_task_self(), (vm_address_t)m.a.mem.address, m.a.mem.size); vm_deallocate(mach_task_self(), (vm_address_t)p, m.a.ports.count * sizeof *p);
    }
    rise(s); return NULL;
}
static void *client(void *id) {
    unsigned me = (unsigned)(uintptr_t)id, r = 17 * (me + 1), turn = 0; int s = sit("client"); mach_port_t self = mach_task_self(), send[SERVERS];
    for (int i = 0; i < SERVERS; i++) send[i] = door[i];
    while (seconds() < until) {
        mach_port_t reply, side; at(s, "make ports"); ok("allocate", mach_port_allocate(self, MACH_PORT_RIGHT_RECEIVE, &reply)); ok("allocate", mach_port_allocate(self, MACH_PORT_RIGHT_RECEIVE, &side)); ok("insert", mach_port_insert_right(self, side, side, MACH_MSG_TYPE_MAKE_SEND));
        unsigned size = rnd(&r) % 3 == 0 ? (rnd(&r) % 20000) * 4 : (rnd(&r) % 256) * 4, key = rnd(&r); unsigned *mem = NULL; if (size) { vm_address_t a = 0; ok("vm_allocate", vm_allocate(self, &a, size, VM_FLAGS_ANYWHERE)); mem = (unsigned *)a; if (!a) break; } unsigned sum = 0; for (unsigned i = 0; i < size / 4; i++) sum += mem[i] = mix(key + i);
        mach_port_t three[3] = {side, side, side}; union any m; memset(&m, 0, sizeof m);
        m.a = (struct ask){.h = {MACH_MSGH_BITS_COMPLEX | MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, MACH_MSG_TYPE_MAKE_SEND_ONCE), sizeof(struct ask), send[rnd(&r) % SERVERS], reply, 0, 100}, .b = {2}, .mem = {.address = mem, .size = size, .deallocate = TRUE, .copy = MACH_MSG_VIRTUAL_COPY, .type = MACH_MSG_OOL_DESCRIPTOR}, .ports = {.address = three, .count = 3, .deallocate = FALSE, .copy = MACH_MSG_PHYSICAL_COPY, .disposition = MACH_MSG_TYPE_COPY_SEND, .type = MACH_MSG_OOL_PORTS_DESCRIPTOR}, .from = me, .turn = ++turn, .size = size, .key = key};
        at(s, "ask and wait for the answer"); asked++; bytes += size; kern_return_t k = mach_msg(&m.a.h, MACH_SEND_MSG | MACH_RCV_MSG, sizeof(struct ask), sizeof m, reply, 0, 0);
        if (k) WRONG("ask", "0x%x %s", k, mach_error_string(k)); else if (m.p.h.msgh_id != 200 || m.p.from != me || m.p.turn != turn || m.p.sum != sum || m.p.key != key) WRONG("answer", "id %d from %u turn %u for %u, sum 0x%x for 0x%x", m.p.h.msgh_id, m.p.from, m.p.turn, turn, m.p.sum, sum);
        at(s, "the three at the side"); for (unsigned i = 0; i < 3; i++) { k = mach_msg(&m.a.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, side, 10000, 0); if (k || m.p.sum != i || m.p.key != key) WRONG("side-message", "%u: 0x%x, %u", i, k, m.p.sum); }
        // a notice when the last receiver goes: of a port whose send right we keep
        if (rnd(&r) % 4 == 0) {
            mach_port_t old = 0, victim; at(s, "dead name"); ok("allocate", mach_port_allocate(self, MACH_PORT_RIGHT_RECEIVE, &victim)); ok("insert", mach_port_insert_right(self, victim, victim, MACH_MSG_TYPE_MAKE_SEND)); ok("request_notification", mach_port_request_notification(self, victim, MACH_NOTIFY_DEAD_NAME, 0, reply, MACH_MSG_TYPE_MAKE_SEND_ONCE, &old));
            ok("mod_refs", mach_port_mod_refs(self, victim, MACH_PORT_RIGHT_RECEIVE, -1)); k = mach_msg(&m.a.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, reply, 10000, 0);
            if (k || m.d.not_header.msgh_id != MACH_NOTIFY_DEAD_NAME || m.d.not_port != victim) WRONG("dead-name-notice", "0x%x id %d name 0x%x for 0x%x", k, m.d.not_header.msgh_id, m.d.not_port, victim); else { dead++; ok("deallocate-the-notice's-reference", mach_port_deallocate(self, victim)); }
            struct plain o = {{MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0), sizeof o, victim, 0, 0, 1}}; k = mach_msg(&o.h, MACH_SEND_MSG, sizeof o, 0, 0, 0, 0); if (k != MACH_SEND_INVALID_DEST) WRONG("send-to-a-dead-name", "0x%x", k); else refused++; ok("deallocate", mach_port_deallocate(self, victim));
        }
        // in and out of a set, by a thread of its own
        if (rnd(&r) % 4 == 0) { mach_port_t mine; at(s, "port set"); ok("allocate-set", mach_port_allocate(self, MACH_PORT_RIGHT_PORT_SET, &mine)); ok("move_member", mach_port_move_member(self, side, mine)); struct plain o = {{MACH_MSGH_BITS(MACH_MSG_TYPE_COPY_SEND, 0), sizeof o, side, 0, 0, 7}, me, turn}; ok("send-to-a-member", mach_msg(&o.h, MACH_SEND_MSG, sizeof o, 0, 0, 0, 0)); k = mach_msg(&m.a.h, MACH_RCV_MSG | MACH_RCV_TIMEOUT, 0, sizeof m, mine, 10000, 0); if (k || m.p.h.msgh_id != 7 || m.p.h.msgh_local_port != side || m.p.turn != turn) WRONG("receive-from-a-set", "0x%x id %d port 0x%x for 0x%x", k, m.p.h.msgh_id, m.p.h.msgh_local_port, side); ok("mod_refs-set", mach_port_mod_refs(self, mine, MACH_PORT_RIGHT_PORT_SET, -1)); }
        at(s, "destroy ports"); ok("destroy", mach_port_mod_refs(self, reply, MACH_PORT_RIGHT_RECEIVE, -1)); ok("destroy", mach_port_mod_refs(self, side, MACH_PORT_RIGHT_RECEIVE, -1)); ok("destroy", mach_port_deallocate(self, side));
    }
    rise(s); return NULL;
}
static void round_(double long_) { pthread_t c[CLIENTS], v[SERVERS + 1]; over = 0; until = seconds() + long_; for (int i = 0; i <= SERVERS; i++) pthread_create(&v[i], NULL, server, NULL); for (long i = 0; i < CLIENTS; i++) pthread_create(&c[i], NULL, client, (void *)i); for (int i = 0; i < CLIENTS; i++) pthread_join(c[i], NULL); over = 1; for (int i = 0; i <= SERVERS; i++) pthread_join(v[i], NULL); }
int main(void) {
    watch(); mach_port_t self = mach_task_self(); mach_port_allocate(self, MACH_PORT_RIGHT_PORT_SET, &set); for (int i = 0; i < SERVERS; i++) { mach_port_allocate(self, MACH_PORT_RIGHT_RECEIVE, &door[i]); mach_port_insert_right(self, door[i], door[i], MACH_MSG_TYPE_MAKE_SEND); mach_port_move_member(self, door[i], set); }
    double all = budget(20); round_(all * 0.1); usleep(200000); unsigned a = names(); unsigned long a0 = asked; round_(all * 0.45); usleep(200000); unsigned b = names(); round_(all * 0.45); usleep(200000); unsigned c = names();
    note("messages", "%lu asked, %lu answered, %lu to ports that came, %lu notices, %lu refused by a dead name, %.0f MB out of line", asked, answered, moved, dead, refused, bytes / 1e6);
    // threads and libraries may keep a few names; the storm made at least two for each question
    note("port-names", "%u after a warm-up, %u and %u after %lu more questions", a, b, c, asked - a0);
    if (asked - a0 > 200) CHECK("no-port-left-over", c < a + 40, "%u names more after %lu questions", c - a, asked - a0);
    CHECK("every-question-answered", asked == answered, "%lu asked, %lu answered", asked, answered);
    return finish("messages-exact");
}
