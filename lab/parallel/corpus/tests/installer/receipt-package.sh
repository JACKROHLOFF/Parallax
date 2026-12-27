#!/bin/sh
set -eu
umask 022
# receipt-package.sh [INSTALLER]: run inside a disposable Darling guest as its ordinary user, like src/external/installer/tests/scripted-package.sh.
# A small product package asks for the receipt of an earlier one in its JavaScript (my.target.receiptForIdentifier, as macFUSE's does) and gives its choice accordingly: it is installed only the first time.
# Its script writes down what the installer hands it: four arguments, the last one "/".
installer=${1:-/usr/sbin/installer}
d=$(/usr/bin/mktemp -d /private/tmp/darling-receipt.XXXXXX)
id="org.darling.project.receipt.${d##*.}"
cleanup() {
    /usr/bin/pkgutil --forget "$id" >/dev/null 2>&1 || :
    rm -r "$d"
}
trap cleanup EXIT
mkdir "$d/files" "$d/scripts" "$d/product" "$d/product/part.pkg" "$d/target"
echo 'Darling receipt payload' >"$d/files/receipt.txt"
cat >"$d/scripts/postinstall" <<'SCRIPT'
#!/bin/sh
printf '%s|%s\n' "$#" "$4" >>"$3/arguments"
SCRIPT
chmod 0755 "$d/scripts/postinstall"
(cd "$d/files"; echo receipt.txt | /usr/bin/cpio -o -H odc | /usr/bin/gzip -c) >"$d/product/part.pkg/Payload"
(cd "$d/scripts"; echo postinstall | /usr/bin/cpio -o -H odc | /usr/bin/gzip -c) >"$d/product/part.pkg/Scripts"
echo "<pkg-info format-version=\"2\" identifier=\"$id\" version=\"1.5\" install-location=\"/\" auth=\"none\"><payload installKBytes=\"1\" numberOfFiles=\"1\"/><scripts><postinstall file=\"./postinstall\"/></scripts></pkg-info>" >"$d/product/part.pkg/PackageInfo"
cat >"$d/product/Distribution" <<XML
<?xml version="1.0" encoding="utf-8"?>
<installer-gui-script minSpecVersion="1">
    <title>Darling receipt test</title>
    <options customize="allow" require-scripts="true"/>
    <script><![CDATA[
function first() {
    var old = my.target.receiptForIdentifier('$id');
    if (old && old.version != '1.5') system.log('wrong version ' + old.version);
    return !old;
}
]]></script>
    <choices-outline><line choice="part"/></choices-outline>
    <choice id="part" title="part" start_selected="first()" start_enabled="true"><pkg-ref id="$id"/></choice>
    <pkg-ref id="$id" version="1.5" installKBytes="1">#part.pkg</pkg-ref>
</installer-gui-script>
XML
(cd "$d/product"; /usr/bin/xar -cf "$d/product.pkg" Distribution part.pkg)
"$installer" -pkg "$d/product.pkg" -target "$d/target"
/usr/bin/cmp "$d/files/receipt.txt" "$d/target/receipt.txt"
test "$(cat "$d/target/arguments")" = '4|/'
/usr/bin/pkgutil --pkg-info "$id" | /usr/bin/grep -q 'version: 1.5'
"$installer" -pkg "$d/product.pkg" -target "$d/target" || :
test "$(/usr/bin/wc -l <"$d/target/arguments")" -eq 1
echo "receipt-package: right"
