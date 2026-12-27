// Prints what each resource property of a file, a folder, a symbolic link and the volume "/" is.
#import <Foundation/Foundation.h>
#include <sys/stat.h>
#include <sys/xattr.h>
#include <unistd.h>
static void show(NSString *what, NSURL *url, NSArray *keys) {
    for (NSURLResourceKey key in keys) {
        id value = nil; NSError *error = nil;
        BOOL ok = [url getResourceValue:&value forKey:key error:&error];
        NSString *text = [[value description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "];
        if (text.length > 60) text = [text substringToIndex:60];
        printf("%s\t%s\t%s\t%s\t%s\n", what.UTF8String, key.UTF8String, ok ? "yes" : "NO", value ? [value className].UTF8String : "nil", value ? text.UTF8String : error ? [NSString stringWithFormat:@"%@ %ld", error.domain, (long)error.code].UTF8String : "-");
    }
}
int main(void) { @autoreleasepool {
    NSArray *keys = @[
NSURLAddedToDirectoryDateKey,
NSURLApplicationIsScriptableKey,
NSURLAttributeModificationDateKey,
NSURLCanonicalPathKey,
NSURLContentAccessDateKey,
NSURLContentModificationDateKey,
NSURLContentTypeKey,
NSURLCreationDateKey,
NSURLCustomIconKey,
NSURLDirectoryEntryCountKey,
NSURLDocumentIdentifierKey,
NSURLEffectiveIconKey,
NSURLFileAllocatedSizeKey,
NSURLFileContentIdentifierKey,
NSURLFileIdentifierKey,
NSURLFileProtectionKey,
NSURLFileResourceIdentifierKey,
NSURLFileResourceTypeKey,
NSURLFileSecurityKey,
NSURLFileSizeKey,
NSURLGenerationIdentifierKey,
NSURLHasHiddenExtensionKey,
NSURLIsAliasFileKey,
NSURLIsApplicationKey,
NSURLIsDirectoryKey,
NSURLIsExcludedFromBackupKey,
NSURLIsExecutableKey,
NSURLIsHiddenKey,
NSURLIsMountTriggerKey,
NSURLIsPackageKey,
NSURLIsPurgeableKey,
NSURLIsReadableKey,
NSURLIsRegularFileKey,
NSURLIsSparseKey,
NSURLIsSymbolicLinkKey,
NSURLIsSystemImmutableKey,
NSURLIsUbiquitousItemKey,
NSURLIsUserImmutableKey,
NSURLIsVolumeKey,
NSURLIsWritableKey,
NSURLLabelColorKey,
NSURLLabelNumberKey,
NSURLLinkCountKey,
NSURLLocalizedLabelKey,
NSURLLocalizedNameKey,
NSURLLocalizedTypeDescriptionKey,
NSURLMayHaveExtendedAttributesKey,
NSURLMayShareFileContentKey,
NSURLNameKey,
NSURLParentDirectoryURLKey,
NSURLPathKey,
NSURLPreferredIOBlockSizeKey,
NSURLQuarantinePropertiesKey,
NSURLTagNamesKey,
NSURLThumbnailDictionaryKey,
NSURLThumbnailKey,
NSURLTotalFileAllocatedSizeKey,
NSURLTotalFileSizeKey,
NSURLTypeIdentifierKey,
NSURLUbiquitousItemContainerDisplayNameKey,
NSURLUbiquitousItemDownloadRequestedKey,
NSURLUbiquitousItemDownloadingErrorKey,
NSURLUbiquitousItemDownloadingStatusKey,
NSURLUbiquitousItemHasUnresolvedConflictsKey,
NSURLUbiquitousItemIsDownloadedKey,
NSURLUbiquitousItemIsDownloadingKey,
NSURLUbiquitousItemIsExcludedFromSyncKey,
NSURLUbiquitousItemIsSharedKey,
NSURLUbiquitousItemIsSyncPausedKey,
NSURLUbiquitousItemIsUploadedKey,
NSURLUbiquitousItemIsUploadingKey,
NSURLUbiquitousItemPercentDownloadedKey,
NSURLUbiquitousItemPercentUploadedKey,
NSURLUbiquitousItemSupportedSyncControlsKey,
NSURLUbiquitousItemUploadingErrorKey,
NSURLUbiquitousSharedItemCurrentUserPermissionsKey,
NSURLUbiquitousSharedItemCurrentUserRoleKey,
NSURLUbiquitousSharedItemMostRecentEditorNameComponentsKey,
NSURLUbiquitousSharedItemOwnerNameComponentsKey,
NSURLVolumeAvailableCapacityForImportantUsageKey,
NSURLVolumeAvailableCapacityForOpportunisticUsageKey,
NSURLVolumeAvailableCapacityKey,
NSURLVolumeCreationDateKey,
NSURLVolumeIdentifierKey,
NSURLVolumeIsAutomountedKey,
NSURLVolumeIsBrowsableKey,
NSURLVolumeIsEjectableKey,
NSURLVolumeIsEncryptedKey,
NSURLVolumeIsInternalKey,
NSURLVolumeIsJournalingKey,
NSURLVolumeIsLocalKey,
NSURLVolumeIsReadOnlyKey,
NSURLVolumeIsRemovableKey,
NSURLVolumeIsRootFileSystemKey,
NSURLVolumeLocalizedFormatDescriptionKey,
NSURLVolumeLocalizedNameKey,
NSURLVolumeMaximumFileSizeKey,
NSURLVolumeMountFromLocationKey,
NSURLVolumeNameKey,
NSURLVolumeResourceCountKey,
NSURLVolumeSubtypeKey,
NSURLVolumeSupportsAccessPermissionsKey,
NSURLVolumeSupportsAdvisoryFileLockingKey,
NSURLVolumeSupportsCasePreservedNamesKey,
NSURLVolumeSupportsCaseSensitiveNamesKey,
NSURLVolumeSupportsCompressionKey,
NSURLVolumeSupportsExclusiveRenamingKey,
NSURLVolumeSupportsExtendedSecurityKey,
NSURLVolumeSupportsFileCloningKey,
NSURLVolumeSupportsFileProtectionKey,
NSURLVolumeSupportsHardLinksKey,
NSURLVolumeSupportsImmutableFilesKey,
NSURLVolumeSupportsJournalingKey,
NSURLVolumeSupportsPersistentIDsKey,
NSURLVolumeSupportsRenamingKey,
NSURLVolumeSupportsRootDirectoryDatesKey,
NSURLVolumeSupportsSparseFilesKey,
NSURLVolumeSupportsSwapRenamingKey,
NSURLVolumeSupportsSymbolicLinksKey,
NSURLVolumeSupportsVolumeSizesKey,
NSURLVolumeSupportsZeroRunsKey,
NSURLVolumeTotalCapacityKey,
NSURLVolumeTypeNameKey,
NSURLVolumeURLForRemountingKey,
NSURLVolumeURLKey,
NSURLVolumeUUIDStringKey,
    ];
    NSString *base = [NSTemporaryDirectory() stringByAppendingPathComponent:[NSString stringWithFormat:@"url-keys-%d", getpid()]];
    NSFileManager *files = NSFileManager.defaultManager;
    [files createDirectoryAtPath:base withIntermediateDirectories:YES attributes:nil error:NULL];
    NSURL *folder = [NSURL fileURLWithPath:base isDirectory:YES], *file = [folder URLByAppendingPathComponent:@"note.txt"], *link = [folder URLByAppendingPathComponent:@"link"];
    [[NSMutableData dataWithLength:5000] writeToURL:file atomically:NO];
    symlink("note.txt", link.fileSystemRepresentation);
    show(@"file", file, keys); show(@"folder", folder, keys); show(@"link", link, keys); show(@"volume", [NSURL fileURLWithPath:@"/"], keys);
    NSError *error = nil;
#define SET(U, V, K) do { NSURL *u = [NSURL fileURLWithPath:(U).path]; error = nil; BOOL ok = [u setResourceValue:V forKey:K error:&error]; id back = nil; [[NSURL fileURLWithPath:(U).path] getResourceValue:&back forKey:K error:NULL]; \
    printf("set\t%s\t%s\t%s\t%s\n", K.UTF8String, ok ? "yes" : "NO", back ? [back className].UTF8String : "nil", [[back description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "].UTF8String); } while (0)
    SET(file, (@[@"Red", @"Work"]), NSURLTagNamesKey);
    SET(file, @YES, NSURLIsExcludedFromBackupKey);
    SET(file, @2, NSURLLabelNumberKey);
    char names[2048]; ssize_t length = listxattr(file.fileSystemRepresentation, names, sizeof names, 0);
    for (char *name = names; length > 0 && name < names + length; name += strlen(name) + 1) {
        char bytes[2048]; ssize_t size = getxattr(file.fileSystemRepresentation, name, bytes, sizeof bytes, 0, 0);
        id plist = size > 0 ? [NSPropertyListSerialization propertyListWithData:[NSData dataWithBytes:bytes length:size] options:0 format:NULL error:NULL] : nil;
        printf("attribute\t%s\t%ld\t%s\n", name, (long)size, plist ? [[plist description] stringByReplacingOccurrencesOfString:@"\n" withString:@" "].UTF8String : "");
    }
    SET(file, @NO, NSURLIsExcludedFromBackupKey); SET(file, @[], NSURLTagNamesKey); SET(file, @0, NSURLLabelNumberKey);
    [files removeItemAtPath:base error:NULL];
} return 0; }
