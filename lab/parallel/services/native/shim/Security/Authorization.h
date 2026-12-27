#pragma once
typedef const struct AuthorizationOpaqueRef *AuthorizationRef;
typedef unsigned AuthorizationFlags;
typedef struct { const char *name; size_t valueLength; void *value; unsigned flags; } AuthorizationItem;
typedef struct { unsigned count; AuthorizationItem *items; } AuthorizationItemSet, AuthorizationRights, AuthorizationEnvironment;
