/* svc_wifi.c against a mock NetworkManager (check_wifi.py). */
#include "svc_wifi.h"
#include "svc_bus.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int failures, checks;
#define CHECK(c) do { checks++; if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); failures++; } } while (0)
#define WAIT(c) do { int w; for (w = 0; w < 300 && !(c); w++) usleep(10000); CHECK(c); } while (0)
static volatile int seen[4];
static void heard(void* context, enum svc_wifi_event event, const char* interface) { (void) context; CHECK(interface && !strcmp(interface, "wlan0")); seen[event]++; }

int main(void)
{
	struct svc_wifi_state s;
	struct svc_wifi_network *found = NULL, home, cafe, nowhere = { .ssid = "Nowhere", .ssid_length = 7 };
	char** names;
	int count = 0;

	names = svc_wifi_interfaces(&count);
	CHECK(count == 1 && !strcmp(names[0], "wlan0"));
	svc_free_strings(names, count);
	CHECK(svc_wifi_get_state("wlan9", &s) == SVC_WIFI_NO_INTERFACE);
	CHECK(svc_wifi_get_state(NULL, &s) == SVC_WIFI_OK && s.power && s.connected && s.routed && s.mode == 1 && s.rate == 866.7 && !strcmp(s.address, "AA:BB:CC:00:11:22"));
	CHECK(!strcmp((char*) s.network.ssid, "Home") && s.network.rssi == -52 && s.network.channel == 36 && s.network.band == 2 && s.network.width == 3 && s.network.security == SVC_WIFI_WPA3_TRANSITION);
	svc_wifi_listen(heard, NULL);
	CHECK(svc_wifi_scan("wlan0", 1, &found, &count) == SVC_WIFI_OK && count == 5);
	CHECK(!strcmp((char*) found[0].ssid, "Home") && found[4].ssid_length == 0 && found[1].band == 1 && found[1].channel == 6 && found[1].security == SVC_WIFI_OPEN);
	CHECK(found[2].security == SVC_WIFI_WPA2_ENTERPRISE && found[2].channel == 5 && found[2].band == 3 && found[3].security == SVC_WIFI_WPA_PERSONAL_MIXED && found[4].security == SVC_WIFI_WEP);
	home = found[0]; cafe = found[3];
	free(found);
	WAIT(seen[SVC_WIFI_SCANNED] > 0);
	names = svc_wifi_known(&count);
	CHECK(count == 1 && !strcmp(names[0], "Home"));
	svc_free_strings(names, count);

	CHECK(svc_wifi_join("wlan0", &nowhere, NULL) == SVC_WIFI_NOT_FOUND);
	CHECK(svc_wifi_join("wlan0", &cafe, "wrong") == SVC_WIFI_WRONG_PASSWORD);
	names = svc_wifi_known(&count);
	CHECK(count == 1);  /* nothing is left of the attempt */
	svc_free_strings(names, count);
	CHECK(svc_wifi_join("wlan0", &cafe, "right password") == SVC_WIFI_OK);
	CHECK(svc_wifi_get_state("wlan0", &s) == SVC_WIFI_OK && !strcmp((char*) s.network.ssid, "Cafe"));
	WAIT(seen[SVC_WIFI_LINK_CHANGED] > 0 && seen[SVC_WIFI_NETWORK_CHANGED] > 0);
	CHECK(svc_wifi_join("wlan0", &home, NULL) == SVC_WIFI_OK);  /* a known one needs no password */
	CHECK(svc_wifi_disconnect("wlan0") == SVC_WIFI_OK && svc_wifi_get_state("wlan0", &s) == SVC_WIFI_OK && !s.connected && s.rate == 0);
	CHECK(svc_wifi_set_power(0) == SVC_WIFI_OK && svc_wifi_get_state("wlan0", &s) == SVC_WIFI_OK && !s.power && s.mode == 0);
	WAIT(seen[SVC_WIFI_POWER_CHANGED] > 0);
	CHECK(svc_wifi_scan("wlan0", 1, &found, &count) == SVC_WIFI_POWER_OFF);
	CHECK(svc_wifi_set_power(1) == SVC_WIFI_REFUSED);  /* the mock says so the second time */
	svc_wifi_listen(NULL, NULL);
	printf("%d checks, %d failed\n", checks, failures);
	return failures != 0;
}
