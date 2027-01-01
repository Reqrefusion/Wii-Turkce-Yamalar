# Wii Dosya Taraması

`araclar/dosya_tara.py` her oyunun dosya sistemini `wit files` ile listeler ve
çeviri adayı dosya türlerini sayar. Aday sayıları yalnızca ön taramadır;
dosyanın gerçekten metin içerip içermediği oyun klasöründeki çalışmayla doğrulanır.

| ID6 | Oyun | Veri dosyası | msbt | bmg | csv | metin | font | arşiv |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `RJ2E52` | 007: Quantum of Solace | 587 | 0 | 0 | 2 | 2 | 0 | 12 |
| `S2EP41` | ABBA: You Can Dance | 84 | 0 | 0 | 2 | 2 | 5 | 12 |
| `SAVX5G` | Alvin and the Chipmunks: The Squeakquel | 3844 | 0 | 0 | 2 | 3 | 0 | 11 |
| `S7DP52` | Angry Birds: Star Wars | 105 | 0 | 0 | 2 | 10 | 5 | 11 |
| `RV9P78` | Avatar: The Legend of Aang - Into the Inferno | 533 | 0 | 0 | 2 | 4 | 0 | 11 |
| `RBWP01` | Battalion Wars 2 | 7279 | 0 | 0 | 4 | 54 | 0 | 16 |
| `S5TPAF` | Ben 10: Omniverse | 6576 | 0 | 0 | 1 | 2 | 0 | 11 |
| `RVVP78` | Big Beach Sports | 2587 | 0 | 0 | 2 | 6 | 0 | 11 |
| `RBBP99` | Bomberman Land Wii | 32 | 0 | 0 | 0 | 1 | 0 | 0 |
| `SAJP52` | Cabela's Survival: Shadows of Katmai | 70 | 0 | 0 | 0 | 1 | 0 | 1 |
| `SC7E52` | Call of Duty: Black Ops | 397 | 0 | 0 | 5 | 3 | 0 | 29 |
| `RJAP52` | Call of Duty: Modern Warfare - Reflex Edition | 413 | 0 | 0 | 5 | 3 | 0 | 29 |
| `RVYP52` | Call of Duty: World at War | 4104 | 0 | 0 | 5 | 3 | 0 | 29 |
| `SCYY4Q` | Cars 2 | 1554 | 0 | 0 | 2 | 37 | 0 | 11 |
| `R6OP78` | Cars Race-O-Rama | 454 | 0 | 0 | 0 | 2 | 0 | 5 |
| `R69P36` | Colin McRae: DiRT 2 | 1481 | 0 | 0 | 215 | 354 | 0 | 11 |
| `SC2E8P` | Conduit 2 | 835 | 0 | 0 | 2 | 5 | 6 | 14 |
| `RQJE7D` | Crash of the Titans | 37 | 0 | 0 | 2 | 3 | 0 | 8 |
| `RC8E7D` | Crash: Mind Over Mutant | 35 | 0 | 0 | 2 | 3 | 0 | 9 |
| `RZJP69` | Dead Space: Extraction | 93 | 0 | 0 | 4 | 4 | 0 | 18 |
| `SEMP4Q` | Disney Epic Mickey | 3389 | 0 | 0 | 4 | 216 | 0 | 11 |
| `SERP4Q` | Disney Epic Mickey 2: The Power of Two | 3060 | 0 | 0 | 2 | 12 | 0 | 11 |
| `R2KP54` | Don King Boxing | 3102 | 0 | 0 | 17 | 800 | 1 | 1164 |
| `SF8P01` | Donkey Kong Country Returns | 418 | 0 | 0 | 2 | 2 | 0 | 11 |
| `RDKE01` | Donkey Kong: Barrel Blast | 987 | 0 | 0 | 2 | 30 | 2 | 210 |
| `R49P01` | Donkey Kong: Jungle Beat | 669 | 0 | 0 | 1 | 2 | 0 | 547 |
| `RDSPAF` | Dragon Ball Z: Budokai Tenkaichi 3 | 68 | 0 | 0 | 2 | 2 | 0 | 8 |
| `R7GPAF` | Dragon Ball: Revenge of King Piccolo | 2520 | 0 | 0 | 1 | 2 | 160 | 836 |
| `RCVP41` | Far Cry: Vengeance | 167 | 0 | 0 | 4 | 3 | 0 | 16 |
| `RFEP01` | Fire Emblem: Radiant Dawn | 14873 | 0 | 0 | 1 | 2 | 0 | 2 |
| `R22P01` | FlingSmash | 1790 | 0 | 0 | 182 | 2 | 125 | 295 |
| `SRXE52` | Generator Rex: Agent of Providence | 206 | 0 | 0 | 0 | 2 | 0 | 0 |
| `RGSP8P` | Ghost Squad | 9232 | 0 | 0 | 4 | 3 | 0 | 16 |
| `RIAP52` | Ice Age 3: Dawn of the Dinosaurs | 97 | 0 | 0 | 2 | 2 | 0 | 11 |
| `SDNP41` | Just Dance | 1205 | 0 | 0 | 2 | 4 | 0 | 11 |
| `SJOP41` | Just Dance 2014 | 111 | 0 | 0 | 2 | 3 | 2 | 12 |
| `SE3P41` | Just Dance 2015 | 78 | 0 | 0 | 2 | 2 | 0 | 9 |
| `S5EP41` | Just Dance 2019 | 80 | 0 | 0 | 2 | 3 | 0 | 9 |
| `S2UP41` | Just Dance 2020 | 81 | 0 | 0 | 3 | 4 | 0 | 9 |
| `SJDX41` | Just Dance 3 Special Edition | 70 | 0 | 0 | 2 | 2 | 2 | 10 |
| `SJZP41` | Just Dance Kids | 381 | 0 | 0 | 2 | 2 | 0 | 95 |
| `SJTP41` | Just Dance: Best Of | 92 | 0 | 0 | 2 | 2 | 2 | 12 |
| `SUKP01` | Kirby's Adventure Wii | 2531 | 100 | 0 | 2 | 2 | 14 | 11 |
| `S72E01` | Kirby's Dream Collection: Special Edition | 997 | 18 | 0 | 4 | 5 | 9 | 26 |
| `RK5P01` | Kirby's Epic Yarn | 3006 | 0 | 0 | 2 | 5 | 1 | 11 |
| `SKUP78` | Kung Fu Panda 2 | 2718 | 0 | 0 | 0 | 2 | 0 | 0 |
| `RLGP64` | LEGO Star Wars: The Complete Saga | 14218 | 0 | 0 | 5 | 1263 | 55 | 16 |
| `SD5PTV` | Lernerfolg Grundschule Deutsch | 13201 | 0 | 0 | 1561 | 16 | 11 | 95 |
| `SD6PTV` | Lernerfolg Grundschule Englisch | 11679 | 0 | 0 | 866 | 19 | 11 | 95 |
| `SD7PTV` | Lernerfolg Grundschule Mathematik | 11665 | 0 | 0 | 1833 | 20 | 11 | 95 |
| `RZAPTV` | Lernerfolg Grundschule Power Math | 3062 | 0 | 0 | 5 | 49 | 1 | 30 |
| `RZZP8P` | MadWorld | 2042 | 0 | 0 | 16 | 51 | 0 | 11 |
| `SIIP8P` | Mario & Sonic at the London 2012 Olympic Games | 3839 | 0 | 0 | 0 | 1 | 0 | 0 |
| `ROLP8P` | Mario & Sonic at the Olympic Winter Games | 10665 | 0 | 0 | 2 | 11 | 1 | 914 |
| `RMCP01` | Mario Kart Channel | 2062 | 0 | 0 | 1 | 3 | 0 | 1822 |
| `RMAP01` | Mario Power Tennis | 3708 | 0 | 0 | 5 | 3 | 0 | 32 |
| `RM2E69` | Medal of Honor: Heroes 2 | 922 | 0 | 0 | 2 | 30 | 1 | 10 |
| `RMVE69` | Medal of Honor: Vanguard | 394 | 0 | 0 | 0 | 52 | 0 | 0 |
| `RMLEH4` | Metal Slug Anthology | 89 | 0 | 0 | 4 | 9 | 0 | 16 |
| `R3MP01` | Metroid Prime: Trilogy | 755 | 0 | 0 | 0 | 3 | 0 | 36 |
| `SMOY41` | Michael Jackson: The Experience - Special Edition | 85 | 0 | 0 | 2 | 3 | 4 | 12 |
| `RM4P41` | Monster 4x4: World Circuit | 751 | 0 | 0 | 4 | 35 | 0 | 16 |
| `RKMP5D` | Mortal Kombat: Armageddon | 1032 | 0 | 0 | 2 | 350 | 0 | 8 |
| `RQ8E08` | MotoGP 08 | 149 | 0 | 0 | 5 | 3 | 0 | 29 |
| `RSFP99` | Muramasa: The Demon Blade | 3010 | 0 | 0 | 5 | 3 | 0 | 29 |
| `SFIP01` | Mystery Case Files: The Malgrave Incident | 2198 | 10 | 0 | 2 | 407 | 0 | 11 |
| `RNSE69` | Need for Speed Carbon | 21 | 0 | 0 | 0 | 1 | 0 | 0 |
| `SNHE69` | Need for Speed: Hot Pursuit | 897 | 0 | 0 | 2 | 13 | 3 | 11 |
| `R7XE69` | Need for Speed: Nitro | 1301 | 0 | 0 | 2 | 4 | 0 | 12 |
| `RNPE69` | Need for Speed: ProStreet | 23 | 0 | 0 | 0 | 1 | 0 | 0 |
| `SMNP01` | New Super Mario Bros. Wii | 1220 | 0 | 0 | 2 | 2 | 20 | 836 |
| `SX3P01` | Pandora's Tower | 13299 | 10334 | 0 | 2 | 3 | 0 | 11 |
| `R9IP01` | Pikmin | 3339 | 0 | 5 | 5 | 59 | 5 | 59 |
| `R92P01` | Pikmin 2 | 2378 | 0 | 6 | 5 | 617 | 5 | 1479 |
| `R7PP01` | Punch-Out!! | 6216 | 0 | 0 | 2 | 71 | 0 | 10 |
| `RPGE5D` | Rampage: Total Destruction | 455 | 0 | 0 | 2 | 3 | 0 | 8 |
| `RD2X41` | Red Steel 2 | 291 | 0 | 0 | 2 | 2 | 12 | 13 |
| `RB4P08` | Resident Evil 4: Wii Edition | 2259 | 0 | 0 | 2 | 3 | 33 | 8 |
| `SOME01` | Rhythm Heaven Fever | 363 | 0 | 0 | 5 | 3 | 0 | 336 |
| `RQNPWR` | Scooby-Doo! First Frights | 12418 | 0 | 0 | 0 | 1 | 0 | 0 |
| `RT5P8P` | SEGA Superstars Tennis | 17 | 0 | 0 | 0 | 1 | 0 | 1 |
| `SB3P08` | Sengoku Basara: Samurai Heroes | 19467 | 0 | 0 | 0 | 3 | 1 | 8114 |
| `R2VP01` | Sin and Punishment: Successor of the Skies | 277 | 0 | 0 | 2 | 2 | 2 | 104 |
| `R3RP8P` | Sonic & SEGA All-Stars Racing | 18468 | 0 | 0 | 2 | 197 | 0 | 12 |
| `RENP8P` | Sonic and the Black Knight | 928 | 0 | 0 | 2 | 21 | 0 | 11 |
| `SNCP8P` | Sonic Colours | 55 | 0 | 0 | 0 | 1 | 0 | 0 |
| `RS9P8P` | Sonic Riders: Zero Gravity | 18 | 0 | 0 | 0 | 1 | 0 | 0 |
| `RSVP8P` | Sonic Unleashed | 5198 | 0 | 0 | 2 | 2 | 1 | 12 |
| `RSWE08` | Spyborgs | 692 | 0 | 0 | 0 | 1 | 0 | 0 |
| `RMGP01` | Super Mario Galaxy | 2394 | 0 | 0 | 1 | 2 | 0 | 2242 |
| `SB4P01` | Super Mario Galaxy 2 | 4662 | 0 | 0 | 1 | 2 | 0 | 3940 |
| `R8PP01` | Super Paper Mario | 2721 | 0 | 0 | 0 | 71 | 3 | 0 |
| `RSBP01` | Super Smash Bros. Brawl | 5894 | 0 | 0 | 0 | 1 | 2 | 4541 |
| `STKE08` | Tatsunoko vs. Capcom: Ultimate All-Stars | 840 | 0 | 0 | 0 | 1 | 0 | 0 |
| `R2TP41` | Teenage Mutant Ninja Turtles: Smash-Up | 732 | 0 | 0 | 0 | 1 | 0 | 411 |
| `SOUP01` | The Legend of Zelda: Skyward Sword | 994 | 0 | 0 | 2 | 2 | 29 | 465 |
| `RZDP01` | The Legend of Zelda: Twilight Princess | 3734 | 0 | 0 | 0 | 1 | 0 | 1906 |
| `R8JPWR` | The Lord of the Rings: Aragorn's Quest | 5489 | 0 | 0 | 5 | 32 | 0 | 29 |
| `SGHE41` | Tom Clancy's Ghost Recon | 2615 | 0 | 0 | 2 | 4 | 0 | 9 |
| `RTAE41` | Tom Clancy's H.A.W.X. 2 | 7420 | 0 | 0 | 2 | 74 | 0 | 9 |
| `SV4E8P` | Virtua Tennis 4 | 89 | 0 | 0 | 0 | 1 | 20 | 3 |
| `RWLP01` | Wario Land: The Shake Dimension | 2385 | 0 | 0 | 1 | 2 | 0 | 9 |
| `RODP01` | WarioWare: Smooth Moves | 1196 | 0 | 0 | 4 | 154 | 0 | 114 |
| `RFPP01` | Wii Fit Plus Channel | 676 | 0 | 0 | 0 | 4 | 0 | 3 |
| `SUPP01` | Wii Party | 7056 | 0 | 0 | 2 | 2 | 0 | 6143 |
| `RHAP01` | Wii Play | 137 | 0 | 0 | 0 | 3 | 0 | 0 |
| `SC8P01` | Wii Play: Motion | 1235 | 156 | 0 | 98 | 1 | 12 | 762 |
| `RSPP01` | Wii Sports | 249 | 0 | 0 | 0 | 3 | 0 | 0 |
| `RZTP01` | Wii Sports Resort | 577 | 0 | 0 | 0 | 2 | 12 | 3 |
| `SX4E01` | Xenoblade Chronicles | 892 | 0 | 0 | 0 | 1 | 0 | 13 |
| `RTZP08` | Zack & Wiki: Quest for Barbaros' Treasure | 4385 | 0 | 0 | 4 | 142 | 4 | 1137 |
