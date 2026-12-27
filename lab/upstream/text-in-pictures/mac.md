# What macOS does in the tests of text-in-pictures

macOS 27.3 (26C62) and 27.3.1 (26C91). Full answers: `../../compat/asked/vision-details.macos`, `package-values.macos`.

- vision_reads_text_and_codes passes.
- **`payloadData` holds the code's raw words, not the text**: QR the data codewords with padding (`10147b5a00ec11…` for 12345), Code 128 the values with start, check sum and stop (`68 21 22 23 0d 11 12 13 14 18 6a` for ABC-1234), Aztec the data codewords, PDF417 all codewords as 16-bit little-endian numbers.
- Boxes of QR and Aztec leave out the quiet zone (one module here). Confidence 1, but about 0.97 for Code 128.
- Text confidence takes the steps 1, 0.5 and 0.3; the fast level gives 0.5 or 0.3 here. An unknown language is no error, nor is an empty list.
- The orientation in the file counts when the handler was told nothing; what the handler was told wins over it.
- **An empty region of interest**: a text request ends the program with signal 5. Codes and rectangles: VNErrorOperationFailed (3), handler called once with the same error. Faces: 3 from the call, but the handler gets "cancelled" (1). Two pixels or less: VNErrorInvalidImage (13).
- An abstract VNRequest or VNImageBasedRequest gives 8, also with an empty region: that is the one check of vision_image_request_handler that fails.
