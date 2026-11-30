# Rotational cipher reference

The `makeMap` helper rotates the lowercase alphabet by `shiftKey`, then walks the 26 source positions. At each position it adds two mappings: lowercase-to-lowercase and uppercase-to-uppercase. Characters outside those 52 letters are intentionally absent from the map and are preserved by `rotate` through its `// $char` fallback.

The refactor names the alphabet, shifted alphabet, index, source letter, and target letter explicitly. It preserves the JSON interface and mapping order. The baseline contract cases are shifts 0, 1, and 26.

Run the focused check with `python3 work/R07-T044/check.py`.
