# What macOS does where the tests of core-image fail

macOS 27.3 (26C62), Apple silicon. Full answers: `../../compat/asked/core-image-values.macos.xz` and `core-image-typed.macos`.

- **coreimage_filters stops at `-[CIZoomBlur setCenter:]`: the way of asking.** Typed properties come with the class method. `+[CIFilter zoomBlurFilter]` answers to `center` and `inputCenter`; `+[CIFilter filterWithName: @"CIZoomBlur"]` only to `inputCenter`. This is so for 242 of 252 filters. Use the class method for typed properties, or `setValue:forKey:`.
- coreimage_recipes isn't built: the name `gray` is taken twice (lines 57 and 170). In the first round only "nine million pixels" failed, with 0.
