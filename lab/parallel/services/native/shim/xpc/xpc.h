#pragma once
#include <dispatch/dispatch.h>
typedef struct native_xpc *NATIVE_OBJECT xpc_object_t, *NATIVE_OBJECT xpc_connection_t, *NATIVE_OBJECT xpc_endpoint_t;
typedef void *xpc_type_t;
typedef void (^xpc_handler_t)(xpc_object_t object);
