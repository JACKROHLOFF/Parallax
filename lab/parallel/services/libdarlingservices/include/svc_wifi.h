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
/*
 * Wi-Fi through NetworkManager on the system bus, in the terms that Core WLAN has. Every call waits for the answer
 * of the service; svc_wifi_scan and svc_wifi_join may take many seconds, as their calls on macOS do.
 */
#ifndef DARLING_SVC_WIFI_H_
#define DARLING_SVC_WIFI_H_

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* The numbers are those of Core WLAN's CWSecurity. */
enum svc_wifi_security {
	SVC_WIFI_OPEN = 0, SVC_WIFI_WEP = 1, SVC_WIFI_WPA_PERSONAL = 2, SVC_WIFI_WPA_PERSONAL_MIXED = 3, SVC_WIFI_WPA2_PERSONAL = 4,
	SVC_WIFI_DYNAMIC_WEP = 6, SVC_WIFI_WPA_ENTERPRISE = 7, SVC_WIFI_WPA_ENTERPRISE_MIXED = 8, SVC_WIFI_WPA2_ENTERPRISE = 9,
	SVC_WIFI_WPA3_PERSONAL = 11, SVC_WIFI_WPA3_ENTERPRISE = 12, SVC_WIFI_WPA3_TRANSITION = 13, SVC_WIFI_OWE = 14, SVC_WIFI_OWE_TRANSITION = 15,
};

struct svc_wifi_network {
	uint8_t ssid[33];   /* ends with a 0 that isn't counted */
	int ssid_length;    /* 0: hidden */
	char bssid[18];
	int rssi;           /* dBm, told from the quality that NetworkManager gives (-100 to -40) */
	int channel, band;  /* band 1: 2.4 GHz, 2: 5 GHz, 3: 6 GHz (CWChannelBand) */
	int width;          /* 1: 20 MHz, 2: 40, 3: 80, 4: 160 (CWChannelWidth), 0: not known */
	int security;
	int ad_hoc;
};

struct svc_wifi_state {
	int power;                         /* the radio is on */
	int connected;                     /* network says to what */
	int routed;                        /* it is what the system reaches the internet through */
	int mode;                          /* CWInterfaceMode: 0 none, 1 station, 2 ad hoc, 3 access point */
	double rate;                       /* Mbit/s */
	char address[18];                  /* the card's own */
	struct svc_wifi_network network;
};

enum svc_wifi_result {
	SVC_WIFI_OK = 0,
	SVC_WIFI_NO_SERVICE = -1,          /* no NetworkManager */
	SVC_WIFI_NO_INTERFACE = -2,
	SVC_WIFI_POWER_OFF = -3,
	SVC_WIFI_REFUSED = -4,             /* the person's session may not do that */
	SVC_WIFI_WRONG_PASSWORD = -5,
	SVC_WIFI_NOT_FOUND = -6,
	SVC_WIFI_TIMEOUT = -7,
	SVC_WIFI_FAILED = -8,
};

/* The names of the Wi-Fi cards, such as wlan0; svc_free_strings (svc_bus.h). */
char** svc_wifi_interfaces(int* count);
enum svc_wifi_result svc_wifi_get_state(const char* interface, struct svc_wifi_state* state);
enum svc_wifi_result svc_wifi_set_power(int on);
/* fresh: ask the card to look again and wait for that (up to 12 s); otherwise what is known. free(*networks). Strongest first. */
enum svc_wifi_result svc_wifi_scan(const char* interface, int fresh, struct svc_wifi_network** networks, int* count);
enum svc_wifi_result svc_wifi_disconnect(const char* interface);
/* Joins and waits until it is up or has failed. password NULL: an open network, or one that the system knows already. */
enum svc_wifi_result svc_wifi_join(const char* interface, const struct svc_wifi_network* network, const char* password);
/* The networks that the system has joined before; svc_free_strings. */
char** svc_wifi_known(int* count);

enum svc_wifi_event { SVC_WIFI_POWER_CHANGED, SVC_WIFI_LINK_CHANGED, SVC_WIFI_NETWORK_CHANGED, SVC_WIFI_SCANNED };
typedef void (*svc_wifi_fn)(void* context, enum svc_wifi_event event, const char* interface);
/* One listener per process; on the bus thread. NULL ends it. */
void svc_wifi_listen(svc_wifi_fn handler, void* context);

#ifdef __cplusplus
}
#endif
#endif
