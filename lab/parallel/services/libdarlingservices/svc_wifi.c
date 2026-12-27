/*
This file is part of Darling.

Copyright (C) 2026 Darling Developers

Darling is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

Darling is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with Darling.  If not, see <http://www.gnu.org/licenses/>.
*/
#include "svc_wifi.h"
#include "svc_networkmanager.h"

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { DEVICE_WIFI = 2, STATE_DISCONNECTED = 30, STATE_ACTIVATED = 100, STATE_FAILED = 120 };
/* NM_DEVICE_STATE_REASON: no secrets, the supplicant's three, and no such network */
enum { REASON_NO_SECRETS = 7, REASON_SUPPLICANT_DISCONNECT = 8, REASON_SUPPLICANT_TIMEOUT = 11, REASON_SSID_NOT_FOUND = 53 };
enum { FLAG_PRIVACY = 1, TKIP = 0x4, CCMP = 0x8, PSK = 0x100, X1 = 0x200, SAE = 0x400, OWE = 0x800, OWE_TM = 0x1000, SUITE_B_192 = 0x2000 };

static enum svc_wifi_result why(const struct svc_fault* fault)
{
	if (strcmp(fault->name, SVC_ERROR_DISCONNECTED) == 0 || strstr(fault->name, "ServiceUnknown") != NULL || strstr(fault->name, "NameHasNoOwner") != NULL)
		return SVC_WIFI_NO_SERVICE;
	if (strstr(fault->name, "PermissionDenied") != NULL || strstr(fault->name, "AccessDenied") != NULL || strstr(fault->name, "NotAuthorized") != NULL)
		return SVC_WIFI_REFUSED;
	return SVC_WIFI_FAILED;
}

static int is_wifi(const char* path, char** name)
{
	struct svc_nm_device_props device;
	int wifi;

	if (svc_nm_device_get_props(path, &device, NULL) != 0)
		return 0;
	wifi = device.device_type == DEVICE_WIFI;
	if (wifi && name != NULL)
		*name = strdup(device.interface);
	svc_nm_device_free_props(&device);
	return wifi;
}

/* The object of the card, or of the first one for NULL. free(). */
static char* find_device(const char* interface, enum svc_wifi_result* result)
{
	struct svc_fault fault = { "", "" };
	char **paths = NULL, *name = NULL, *found = NULL;
	int count = 0, i;

	*result = SVC_WIFI_OK;
	if (svc_nm_get_devices(&paths, &count, 0, &fault) != 0)
	{
		*result = why(&fault);
		return NULL;
	}
	for (i = 0; found == NULL && i < count; i++)
		if (is_wifi(paths[i], &name))
		{
			if (name != NULL && (interface == NULL || strcmp(name, interface) == 0))
				found = strdup(paths[i]);
			free(name);
			name = NULL;
		}
	svc_free_strings(paths, count);
	if (found == NULL)
		*result = SVC_WIFI_NO_INTERFACE;
	return found;
}

char** svc_wifi_interfaces(int* count)
{
	char **paths = NULL, **names, *name;
	int all = 0, i;

	*count = 0;
	if (svc_nm_get_devices(&paths, &all, 0, NULL) != 0)
		return NULL;
	names = calloc((size_t) all + 1, sizeof(*names));
	for (i = 0; names != NULL && i < all; i++)
	{
		name = NULL;
		if (is_wifi(paths[i], &name) && name != NULL)
			names[(*count)++] = name;
	}
	svc_free_strings(paths, all);
	return names;
}

static int security_of(unsigned flags, unsigned wpa, unsigned rsn)
{
	unsigned both = wpa | rsn;

	if (both & SUITE_B_192) return SVC_WIFI_WPA3_ENTERPRISE;
	if (both & X1) return wpa & X1 ? (rsn & X1 ? SVC_WIFI_WPA_ENTERPRISE_MIXED : SVC_WIFI_WPA_ENTERPRISE) : SVC_WIFI_WPA2_ENTERPRISE;
	if (both & SAE) return both & PSK ? SVC_WIFI_WPA3_TRANSITION : SVC_WIFI_WPA3_PERSONAL;
	if (both & PSK) return wpa & PSK ? (rsn & PSK ? SVC_WIFI_WPA_PERSONAL_MIXED : SVC_WIFI_WPA_PERSONAL) : SVC_WIFI_WPA2_PERSONAL;
	if (both & OWE) return SVC_WIFI_OWE;
	if (both & OWE_TM) return SVC_WIFI_OWE_TRANSITION;
	return flags & FLAG_PRIVACY ? SVC_WIFI_WEP : SVC_WIFI_OPEN;
}

static void channel_of(int mhz, int* channel, int* band)
{
	*channel = *band = 0;
	if (mhz == 2484) { *channel = 14; *band = 1; }
	else if (mhz >= 2412 && mhz <= 2472) { *channel = (mhz - 2407) / 5; *band = 1; }
	else if (mhz >= 5000 && mhz < 5925) { *channel = (mhz - 5000) / 5; *band = 2; }
	else if (mhz >= 5925 && mhz <= 7125) { *channel = mhz == 5935 ? 2 : (mhz - 5950) / 5; *band = 3; }
}

static int read_network(const char* path, struct svc_wifi_network* n)
{
	struct svc_nm_ap_props p;

	memset(n, 0, sizeof(*n));
	if (path == NULL || strcmp(path, "/") == 0 || svc_nm_ap_get_props(path, &p, NULL) != 0)
		return -1;
	n->ssid_length = p.ssid_length < 32 ? p.ssid_length : 32;
	if (p.ssid != NULL)
		memcpy(n->ssid, p.ssid, (size_t) n->ssid_length);
	snprintf(n->bssid, sizeof(n->bssid), "%s", p.hw_address != NULL ? p.hw_address : "");
	n->rssi = -40 - (100 - (p.strength > 100 ? 100 : p.strength)) * 60 / 100;  /* the way back of what NetworkManager made of dBm */
	channel_of((int) p.frequency, &n->channel, &n->band);
	n->width = p.bandwidth == 20 ? 1 : p.bandwidth == 40 ? 2 : p.bandwidth == 80 ? 3 : p.bandwidth == 160 ? 4 : 0;
	n->security = security_of(p.flags, p.wpa_flags, p.rsn_flags);
	n->ad_hoc = p.mode == 1;
	svc_nm_ap_free_props(&p);
	return 0;
}

enum svc_wifi_result svc_wifi_get_state(const char* interface, struct svc_wifi_state* state)
{
	enum svc_wifi_result result;
	struct svc_nm_wireless_props card;
	struct svc_nm_device_props device;
	struct svc_nm_props manager;
	struct svc_fault fault = { "", "" };
	char* path;

	memset(state, 0, sizeof(*state));
	if ((path = find_device(interface, &result)) == NULL)
		return result;
	if (svc_nm_get_props(&manager, &fault) == 0)
	{
		state->power = manager.wireless_enabled && manager.wireless_hardware_enabled;
		if (svc_nm_device_get_props(path, &device, &fault) == 0)
		{
			state->connected = device.state == STATE_ACTIVATED;
			state->routed = state->connected && strcmp(device.active_connection, "/") != 0 && strcmp(device.active_connection, manager.primary_connection) == 0;
			svc_nm_device_free_props(&device);
		}
		svc_nm_free_props(&manager);
	}
	if (svc_nm_wireless_get_props(path, &card, &fault) == 0)
	{
		state->mode = !state->power ? 0 : card.mode == 2 ? 1 : card.mode == 1 ? 2 : card.mode == 3 ? 3 : 0;
		state->rate = card.bitrate / 1000.0;
		snprintf(state->address, sizeof(state->address), "%s", card.hw_address);
		if (read_network(card.active_access_point, &state->network) != 0)
			state->connected = 0;
		svc_nm_wireless_free_props(&card);
	}
	if (!state->connected)
		state->rate = 0;
	free(path);
	return fault.name[0] != 0 ? why(&fault) : SVC_WIFI_OK;
}

enum svc_wifi_result svc_wifi_set_power(int on)
{
	struct svc_fault fault = { "", "" };

	return svc_nm_set_wireless_enabled(on, &fault) == 0 ? SVC_WIFI_OK : why(&fault);
}

static int stronger(const void* a, const void* b)
{
	return ((const struct svc_wifi_network*) b)->rssi - ((const struct svc_wifi_network*) a)->rssi;
}

static int64_t last_scan(const char* path)
{
	struct svc_nm_wireless_props card;
	int64_t at = -1;

	if (svc_nm_wireless_get_props(path, &card, NULL) == 0)
	{
		at = card.last_scan;
		svc_nm_wireless_free_props(&card);
	}
	return at;
}

enum svc_wifi_result svc_wifi_scan(const char* interface, int fresh, struct svc_wifi_network** networks, int* count)
{
	enum svc_wifi_result result;
	struct svc_wifi_state state;
	struct svc_fault fault = { "", "" };
	char *path, **points = NULL;
	int all = 0, i;

	*networks = NULL;
	*count = 0;
	if ((path = find_device(interface, &result)) == NULL)
		return result;
	if (svc_wifi_get_state(interface, &state) == SVC_WIFI_OK && !state.power)
	{
		free(path);
		return SVC_WIFI_POWER_OFF;
	}
	if (fresh)
	{
		int64_t before = last_scan(path);

		/* It refuses when it has just looked or is looking: then what it knows is fresh enough, or soon will be. */
		if (svc_nm_wireless_request_scan(path, NULL, 0, &fault) == 0)
			for (i = 0; i < 60 && last_scan(path) == before; i++)
				usleep(200000);
		else if (why(&fault) == SVC_WIFI_NO_SERVICE)
			result = SVC_WIFI_NO_SERVICE;
	}
	if (result == SVC_WIFI_OK && svc_nm_wireless_get_all_access_points(path, &points, &all, 0, &fault) != 0)
		result = why(&fault);
	free(path);
	if (result != SVC_WIFI_OK)
		return result;
	*networks = calloc((size_t) all + 1, sizeof(**networks));
	for (i = 0; *networks != NULL && i < all; i++)
		if (read_network(points[i], &(*networks)[*count]) == 0)
			++*count;
	svc_free_strings(points, all);
	if (*networks != NULL)
		qsort(*networks, (size_t) *count, sizeof(**networks), stronger);
	return *networks != NULL ? SVC_WIFI_OK : SVC_WIFI_FAILED;
}

enum svc_wifi_result svc_wifi_disconnect(const char* interface)
{
	enum svc_wifi_result result;
	struct svc_fault fault = { "", "" };
	char* path = find_device(interface, &result);

	if (path == NULL)
		return result;
	if (svc_nm_device_disconnect(path, 0, &fault) != 0 && strstr(fault.name, "NotActive") == NULL)
		result = why(&fault);
	free(path);
	return result;
}

/* ---- known networks ---- */

static const struct svc_value* setting(const struct svc_value* settings, const char* group, const char* key)
{
	int i;

	for (i = 0; svc_item(settings, i) != NULL; i++)
		if (strcmp(svc_str(svc_item(svc_item(settings, i), 0)), group) == 0)
			return svc_get(svc_item(svc_item(settings, i), 1), key);
	return NULL;
}

/* Calls each with every saved Wi-Fi network until it answers 1 */
static void each_known(int (*each)(void* context, const char* path, const uint8_t* ssid, int length), void* context)
{
	struct svc_value* answer;
	char** paths = NULL;
	int count = 0, i, stop = 0;

	if (svc_nm_settings_list_connections(&paths, &count, 0, NULL) != 0)
		return;
	for (i = 0; !stop && i < count; i++)
	{
		uint8_t* ssid;
		int length = 0;

		if (svc_nm_connection_get_settings(paths[i], &answer, 0, NULL) != 0)
			continue;
		ssid = svc_take_bytes(setting(svc_item(answer, 0), "802-11-wireless", "ssid"), &length);
		if (ssid != NULL && length > 0)
			stop = each(context, paths[i], ssid, length);
		free(ssid);
		svc_value_free(answer);
	}
	svc_free_strings(paths, count);
}

struct names { char** names; int count; };

static int add_name(void* context, const char* path, const uint8_t* ssid, int length)
{
	struct names* n = context;
	char** more;
	int i;

	(void) path;
	for (i = 0; i < n->count; i++)
		if (strcmp(n->names[i], (const char*) ssid) == 0)
			return 0;
	if ((more = realloc(n->names, (size_t) (n->count + 1) * sizeof(*more))) == NULL)
		return 1;
	n->names = more;
	if ((n->names[n->count] = strndup((const char*) ssid, (size_t) length)) != NULL)
		n->count++;
	return 0;
}

char** svc_wifi_known(int* count)
{
	struct names n = { NULL, 0 };

	each_known(add_name, &n);
	*count = n.count;
	return n.names;
}

struct wanted { const struct svc_wifi_network* network; char* path; };

static int is_wanted(void* context, const char* path, const uint8_t* ssid, int length)
{
	struct wanted* w = context;

	if (length != w->network->ssid_length || memcmp(ssid, w->network->ssid, (size_t) length) != 0)
		return 0;
	w->path = strdup(path);
	return 1;
}

/* ---- joining ---- */

struct joining { pthread_mutex_t lock; pthread_cond_t changed; unsigned state, reason; int started; };

static void joined(void* context, const char* path, uint32_t state, uint32_t old, uint32_t reason)
{
	struct joining* j = context;

	(void) path; (void) old;
	pthread_mutex_lock(&j->lock);
	if (state > STATE_DISCONNECTED && state < STATE_ACTIVATED)
		j->started = 1;  /* the end of the connection before this one says nothing about it */
	if (state == STATE_ACTIVATED || state == STATE_FAILED || (j->started && state == STATE_DISCONNECTED && j->state == 0))
	{
		if (j->state != STATE_FAILED)
		{
			j->state = state;
			j->reason = reason;
		}
		pthread_cond_broadcast(&j->changed);
	}
	pthread_mutex_unlock(&j->lock);
}

static struct svc_value* group(const char* name, struct svc_value* values)
{
	struct svc_value* entry = svc_struct();

	entry->type = 'e';
	svc_add(entry, svc_text('s', name));
	svc_add(entry, values);
	return entry;
}

static char* object_of(const char* device, const struct svc_wifi_network* network)
{
	struct svc_wifi_network n;
	char **points = NULL, *found = NULL;
	int all = 0, i, best = -1000;

	if (svc_nm_wireless_get_all_access_points(device, &points, &all, 0, NULL) != 0)
		return NULL;
	for (i = 0; i < all; i++)
		if (read_network(points[i], &n) == 0 && n.ssid_length == network->ssid_length && memcmp(n.ssid, network->ssid, (size_t) n.ssid_length) == 0
			&& (network->bssid[0] == 0 || strcasecmp(n.bssid, network->bssid) == 0) && n.rssi > best)
		{
			best = n.rssi;
			free(found);
			found = strdup(points[i]);
		}
	svc_free_strings(points, all);
	return found;
}

enum svc_wifi_result svc_wifi_join(const char* interface, const struct svc_wifi_network* network, const char* password)
{
	struct joining j = { PTHREAD_MUTEX_INITIALIZER, PTHREAD_COND_INITIALIZER, 0, 0, 0 };
	struct wanted wanted = { network, NULL };
	enum svc_wifi_result result;
	struct svc_fault fault = { "", "" };
	char *device = find_device(interface, &result), *point, *made = NULL;
	struct timespec until;
	unsigned watch;
	int failed;

	if (device == NULL)
		return result;
	if ((point = object_of(device, network)) == NULL)
	{
		free(device);
		return SVC_WIFI_NOT_FOUND;
	}
	watch = svc_nm_device_on_state_changed(device, joined, &j);
	if (password == NULL)
		each_known(is_wanted, &wanted);
	if (wanted.path != NULL)
		failed = svc_nm_activate_connection(wanted.path, device, point, NULL, 30000, &fault);
	else
	{
		struct svc_value *settings = svc_array("{sa{sv}}"), *security;

		if (password != NULL && password[0] != 0)  /* name, address and the rest are filled in from the access point */
		{
			security = svc_array("{sv}");
			if (network->security == SVC_WIFI_WEP)
			{
				svc_put(security, "key-mgmt", svc_text('s', "none"));
				svc_put(security, "wep-key0", svc_text('s', password));
			}
			else
			{
				svc_put(security, "key-mgmt", svc_text('s', network->security == SVC_WIFI_WPA3_PERSONAL ? "sae" : "wpa-psk"));
				svc_put(security, "psk", svc_text('s', password));
			}
			svc_add(settings, group("802-11-wireless-security", security));
		}
		failed = svc_nm_add_and_activate_connection(settings, device, point, &made, NULL, 30000, &fault);
	}
	if (failed)
		result = why(&fault);
	else
	{
		clock_gettime(CLOCK_REALTIME, &until);
		until.tv_sec += 45;
		pthread_mutex_lock(&j.lock);
		while (j.state == 0 && pthread_cond_timedwait(&j.changed, &j.lock, &until) == 0) {}
		result = j.state == STATE_ACTIVATED ? SVC_WIFI_OK : j.state == 0 ? SVC_WIFI_TIMEOUT
			: j.reason >= REASON_NO_SECRETS && j.reason <= REASON_SUPPLICANT_TIMEOUT ? SVC_WIFI_WRONG_PASSWORD : j.reason == REASON_SSID_NOT_FOUND ? SVC_WIFI_NOT_FOUND : SVC_WIFI_FAILED;
		pthread_mutex_unlock(&j.lock);
		if (result != SVC_WIFI_OK && made != NULL)
			svc_nm_connection_delete(made, 0, NULL);  /* a network that was never joined isn't one of the person's */
	}
	svc_unwatch(watch);
	free(made); free(point); free(device); free(wanted.path);
	return result;
}

/* ---- what changes ---- */

static pthread_mutex_t listen_lock = PTHREAD_MUTEX_INITIALIZER;
static svc_wifi_fn listener;
static void* listener_context;
static unsigned watches[4];

static void report(enum svc_wifi_event event, const char* path)
{
	char* name = NULL;
	svc_wifi_fn handler;
	void* context;

	if (path != NULL && !is_wifi(path, &name))
		return;
	pthread_mutex_lock(&listen_lock);
	handler = listener;
	context = listener_context;
	pthread_mutex_unlock(&listen_lock);
	if (handler != NULL)
		handler(context, event, name);
	free(name);
}

static void manager_changed(void* context, const char* path, const struct svc_value* changed, const struct svc_value* invalidated)
{
	(void) context; (void) path; (void) invalidated;
	if (svc_get(changed, "WirelessEnabled") != NULL || svc_get(changed, "WirelessHardwareEnabled") != NULL)
	{
		char** names;
		int count = 0, i;

		names = svc_wifi_interfaces(&count);
		pthread_mutex_lock(&listen_lock);
		svc_wifi_fn handler = listener;
		void* to = listener_context;
		pthread_mutex_unlock(&listen_lock);
		for (i = 0; handler != NULL && i < count; i++)
			handler(to, SVC_WIFI_POWER_CHANGED, names[i]);
		svc_free_strings(names, count);
	}
}

static void card_changed(void* context, const char* path, const struct svc_value* changed, const struct svc_value* invalidated)
{
	(void) context; (void) invalidated;
	if (svc_get(changed, "ActiveAccessPoint") != NULL)
		report(SVC_WIFI_NETWORK_CHANGED, path);
	if (svc_get(changed, "LastScan") != NULL)
		report(SVC_WIFI_SCANNED, path);
}

static void state_changed(void* context, const char* path, uint32_t state, uint32_t old, uint32_t reason)
{
	(void) context; (void) reason;
	if (state != old && (state == STATE_ACTIVATED || old == STATE_ACTIVATED))
		report(SVC_WIFI_LINK_CHANGED, path);
}

void svc_wifi_listen(svc_wifi_fn handler, void* context)
{
	unsigned old[4], begin;
	int i;

	pthread_mutex_lock(&listen_lock);
	begin = listener == NULL && handler != NULL;
	memcpy(old, watches, sizeof(old));
	listener = handler;
	listener_context = context;
	if (handler == NULL)
		memset(watches, 0, sizeof(watches));
	pthread_mutex_unlock(&listen_lock);
	for (i = 0; handler == NULL && i < 4; i++)
		svc_unwatch(old[i]);
	if (begin)
	{
		unsigned made[3] = { svc_nm_on_props(NULL, manager_changed, NULL), svc_nm_wireless_on_props(NULL, card_changed, NULL), svc_nm_device_on_state_changed(NULL, state_changed, NULL) };

		pthread_mutex_lock(&listen_lock);
		memcpy(watches, made, sizeof(made));
		pthread_mutex_unlock(&listen_lock);
	}
}
