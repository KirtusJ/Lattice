# Offline frontend runtime

The gzip archive contains the unchanged Linux x86-64 [Humboldt 0.6.0 executable](https://github.com/KirtusJ/Humboldt/blob/32e42db79d6a222f8ee434e8cf417022855d6b6c/humboldt) from Kirtus Justus, MIT. After decompression its SHA-256 is c78645390d945f449e1641b918d857e2d8fd304234eccc57c333fe3386611294. It supplies the frontend compiler and runtime. Only the checked-in interface and layout programs are run. Their inputs hold data and neither program requests filesystem, network or command powers. Humboldt itself uses Emperor machine code. This alpha does not require a separate Emperor installation.

Static frontend assets are local. Inter Variable Latin and IBM Plex Mono Medium Latin come from @fontsource-variable/inter and @fontsource/ibm-plex-mono 6.0.0 under the SIL Open Font License. Icons are a subset of lucide-static 1.96.0. License texts are adjacent to those files.
