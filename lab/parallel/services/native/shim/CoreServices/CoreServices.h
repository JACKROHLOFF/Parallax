#pragma once
#include <CoreFoundation/CoreFoundation.h>
typedef struct AEDesc { UInt32 descriptorType; void *dataHandle; } AEDesc;
typedef AEDesc AppleEvent, AERecord, AEDescList, AEAddressDesc;
typedef UInt32 AEEventClass, AEEventID, AEKeyword, DescType;
typedef SInt16 AEReturnID;
typedef SInt32 AETransactionID;
typedef UInt32 LSLaunchFlags, LSRolesMask;
typedef SInt32 AESendMode;
