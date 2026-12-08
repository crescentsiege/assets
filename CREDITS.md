# Credits

Original game assets are credited to Crescent Siege under CC BY 4.0. Each asset directory has a `provenance.toml` with its authorship, sources, production method and licence. Generated artwork records its tool, prompt and request identifier in its source directory. The bundled fonts and their licence notices are credited below under OFL-1.1.

## README gallery

All eight published images are by Crescent Siege and licensed under [CC BY 4.0](LICENSE). The gameplay frames come from the Crescent client with the `crescent.base` package. The character studies were rendered in the asset viewer. Select an image name for the full-size WebP.

| Image | Source and preparation |
| --- | --- |
| [Crescent Siege title banner](media/crescent-siege.webp) | Original crescent and water-staff emblem, wordmark set in the bundled Noto Serif, and a crop of the crossing concept art (request A below). Composed by [the banner script](src/readme-art/compose.py). |
| [The crossing at Siltglass Weir](media/crossing.webp) | Concept art, request A. WebP export from the full [original painting](src/readme-art/crossing.png). |
| [The Third Light](media/third-light.webp) | Concept art, request B. Wide crop of [the original Lantern Fen journal painting](src/fen/paint/third-light.png). |
| [Bellwater Green](media/bellwater-green.webp) | In-game at the Bellwater Green market well (zone 1). One local chat line. |
| [Stillmere Quay](media/stillmere-quay.webp) | In-game on the waterfront by the Moon Arch in Stillmere (zone 9), looking along the quay toward the weigh house. One local chat line. |
| [Gate Step](media/gate-step.webp) | In-game cast at the Cistern Stair in Embercut Court (zone 10). The expanding ring, cast message and MP cost are visible. |
| [Travel pack](media/travel-pack.webp) | In-game inventory capture with equipped character, item icons, weight and currency. Full client frame encoded as WebP. |
| [People of the river](media/people-of-the-river.webp) | Four three-quarter renders of the shipped `resident.cschr` models under `package/npc/`, in order `moon-herald`, `bridge-smith`, `sun-herald`, `tally-warden`. Each uses the idle clip at frame 4, joined side by side. |

Bellwater Green, Stillmere Quay and Gate Step were captured in a live Crescent playtest at native 1600 × 900 with engine `46edf796c`. Each WebP preserves the full window after the arrival title faded. The [capture records](media/provenance.toml) give the positions and source-frame hashes.

**Request A · The crossing at Siltglass Weir.** OpenAI ImageGen (`gpt-image`), request `exec-e4f61b3b-657b-4058-b0bc-b20a1c1fe36c`. [Source record](src/readme-art/provenance.toml)

> Paint an original panoramic fantasy concept illustration, landscape 3:2. The focal subject is a working river fortress in the Crescent valley, seen at the last light from the low silver-blue water of the upstream pool. A long timber stop-gate, three massive stone piers, a water-level staff with pale graduated crossbars, exposed winch wheels and a taut chain span the violently foaming spillway. Across the top of the crossing two small companies meet: the Lunar Accord with indigo cloth, pale limestone and silver crescent standards on the left bank; the Solar Dominion with ochre sandstone, bronze and deep crimson sun-disc standards on the right. Keep the soldiers small in relation to the civil engineering, simple practical kettle helms and spears. Stage the gate and one hanging crimson standard in crisp warm afternoon light at right of centre, with a shadowed cluster of indigo-cloaked figures in the lower left and pale atmospheric terraces receding through the center. Make the structure intelligible, with the water above the dam higher than the outflow. Strong diagonal from the foreground water to the far bridge. Painted on textured paper, decisive planar brush strokes, restrained ink contour accents, verdigris-grey shadow, rust red, silver reflections and warm honey light; richly observed surfaces, beautifully composed silhouettes. Edge-to-edge single scene. No typography, border, lettering, interface, signature or watermark.

**Request B · The Third Light.** OpenAI ImageGen (`gpt-image`), request `exec-c6467f4a-f8f4-4e7e-b418-4a44f0a86e3c`. [Source record](src/fen/paint/provenance.toml)

> Square narrative painting for an original illustrated marsh journal. The viewer stands on a weathered plank causeway above three dark peat pools at evening. On the right a tall leaning wicker and timber lamp house, its pierced copper lantern crown restored and lit. Three amber points lead back over the water toward a low reedwright's cottage. In the near left corner an open register with a brass divider rests on a waxed oilskin. Paint distinct sedge and willow silhouettes, warm copper against deep blue green, soft gouache on fine grain paper. Keep the important panorama across the central horizontal band, leave a quiet dark area below for a later caption. No writing, people, lettering or border.

## Original paint sources

| Artwork | Source | Author | Licence |
|---|---|---|---|
| Face study | src/chr/human_f/paint/face.png | Crescent Siege | CC-BY-4.0 |
| Garments study | src/chr/human_f/paint/garments.png | Crescent Siege | CC-BY-4.0 |
| Materials study | src/chr/human_f/paint/materials.png | Crescent Siege | CC-BY-4.0 |
| item/melee material study | src/item/melee/study.png | Crescent Siege | CC-BY-4.0 |
| obj material study | src/obj/study.png | Crescent Siege | CC-BY-4.0 |
| terrain material study | src/terrain/study.png | Crescent Siege | CC-BY-4.0 |
| Bellwater material study | src/reach/paint/reach.png | Crescent Siege | CC-BY-4.0 |
| Bellwater plaster, fieldstone, oak and ashlar study | src/reach/paint/masonry.png | Crescent Siege | CC-BY-4.0 |
| Starter face and horn studies | src/chr/starter/paint/faces.png | Crescent Siege | CC-BY-4.0 |
| Starter travelling clothes | src/chr/starter/paint/cloth.png | Crescent Siege | CC-BY-4.0 |
| The drowned weir | src/sedge/paint/drowned-weir.png | Crescent Siege | CC-BY-4.0 |
| The third light | src/fen/paint/third-light.png | Crescent Siege | CC-BY-4.0 |
| The common warning | src/terrace/paint/common-warning.png | Crescent Siege | CC-BY-4.0 |

The paint sources above were generated with OpenAI ImageGen. Their adjacent provenance records identify the model, original prompt, request and processing script for each image.

## Bellwater interface fonts

- notosans · Noto Project · OFL-1.1 · https://raw.githubusercontent.com/google/fonts/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/notosans/NotoSans%5Bwdth%2Cwght%5D.ttf
- notosans · Noto Project · OFL-1.1 · https://raw.githubusercontent.com/google/fonts/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/notosans/OFL.txt
- notoserif · Noto Project · OFL-1.1 · https://raw.githubusercontent.com/google/fonts/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/notoserif/NotoSerif%5Bwdth%2Cwght%5D.ttf
- notoserif · Noto Project · OFL-1.1 · https://raw.githubusercontent.com/google/fonts/3be84ecb1cb6f259e6766badc72d86fcb28f5232/ofl/notoserif/OFL.txt
- sourcehansanskr · Adobe · OFL-1.1 · https://raw.githubusercontent.com/adobe-fonts/source-han-sans/a4f7cf94edfb9d7ffbdfc4841de276358bd7e0f2/OTF/Korean/SourceHanSansK-Regular.otf
- sourcehansanskr · Adobe · OFL-1.1 · https://raw.githubusercontent.com/adobe-fonts/source-han-sans/a4f7cf94edfb9d7ffbdfc4841de276358bd7e0f2/LICENSE.txt
