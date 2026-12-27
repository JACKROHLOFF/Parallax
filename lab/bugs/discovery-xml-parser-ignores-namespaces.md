---
title: NSXMLParser never tells namespaces
area: discovery
status: new
certainty: measured
apps: 8
functions: 
counted: surveyed apps that send setShouldProcessNamespaces:
needs: parallel/bare
duplicates:
---

## Expected
With `shouldProcessNamespaces`, the element name comes without its prefix, with namespaceURI and qualifiedName; with `shouldReportNamespacePrefixes`, the prefixes are announced (NSXMLParser documentation).

## Actual
Both settings are stored and never used (`NSXMLParser.m` 110 to 127, and nil at 194 and 208): `<b:c>` comes as `b:c` with nil for both. A program that compares the plain name finds nothing and sees no error.

## Evidence
Joined tree (`parallel/tools/combined-tree.sh`, then `lanes.sh`, of `claude/lead-integration` 0a504095), compiled and run in `parallel/bare`: Darling's own AppKit in a plain process, not in Darling and not on macOS. Output of the program below: `element b:c uri nil qname nil`. Lead by detector.
Detector: `setting-never-read`, `-[NSXMLParser setShouldProcessNamespaces:]`
Branch `claude/discovery-audit`, `lab/discovery-audit/`.

## Reproduce
With TREE, WORK as `parallel/bare/README.md` says and BARE its folder: parse `<a xmlns='urn:x' xmlns:b='urn:y'><b:c b:z='1'/></a>` with both settings on and print what `didStartElement` gets: must say `element c uri urn:y qname b:c`.

## Affected
beardie, cmux, duckduckgo, google-gemini, hstracker, sequel-ace, vorssaint, whatsapp.

## Suggested repair
Keep a stack of xmlns attributes for each element; split the name at the first colon.

## Test result
