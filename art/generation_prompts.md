# v0.6 生产素材提示词

日期：2026-11-24。工具：内置 `image_gen.imagegen`，未使用CLI/API回退。
生成原文件复制到本工程art/source，编译时从这些固定文件读取，不在线重新生成。
以下是实际使用的三个最终提示词；工具生成的像素艺术还须经过尺寸/调色板/ROM编译。
引用的旧background.png现已冻结为art/v05_backdrop_before.png，旧play_640x480.png冻结为art/v05_before_640x480.png。

## 背景层

输入1：旧assets/background.png，编辑目标。输入2：references/concept_style_v05.png，右侧风格参考。
输出：source/background_painted_v06.png。transparent_background=false。

```text
Use case: style-transfer. Asset type: production background layer for an FPGA side-view pixel-art game. Image 1 is the EDIT TARGET: a 640x480 background-only layer with NO solid foreground platforms. Image 2 is STYLE REFERENCE; use ONLY its right-hand game scene, not its left scene, labels or character comparisons. Redraw Image 1 with the rich polished pixel art of that right scene. Keep Image 1's exact 4:3 flat orthographic framing and positions: small base building at x26..128 y65..110 with solar panel above; planet around (512,67); three thin ladder spans centered x201 y120..248, x265 y224..340, x481 y342..424; rescue shuttle at x497..609 y393..430; tiny beacon at x618. Leave top 32 rows and bottom 32 rows almost black for external HUD. Paint deep navy-to-purple night sky, small restrained stars, softly luminous violet ringed planet, multiple finely sculpted distant mountain layers with broken thin lavender ridge illumination and mist, dark indigo cave void and irregular natural rock facets behind the playable terrain. Artfully balanced contrasts, beautiful crisp pixel shapes and intricate hand-authored detail; subtle warm service lights, cyan reflections. Base and ship should have convincing 1-pixel outlines, metal highlights, teal glazing and warm orange accents. CRITICAL: this is a BACKDROP, so do NOT add any foreground collision platforms, brick floors, free-standing stone columns, gold sand, lava/water pools, collectible crystals, player, enemies, writing, HUD, dialogs, frames, diagrams, or new structures. Dark cave negative space below y210 must remain open for separately rendered terrain. Match the rich atmosphere and professional finished quality of the RIGHT reference. No watermark. Output the single complete 4:3 image only, not a comparison sheet.
```

## 岩面源图

输入1：旧build/reports/play_640x480.png，几何参考。输入2：references/concept_style_v05.png，右侧风格参考。
输出：source/terrain_painted_v06.png。transparent_background=false。
只读取当前初始石头位置的岩面颜色，丢弃图中其他内容；可交互布局由world.hex决定。

```text
Use case: style-transfer. Production asset: high quality stone surface painting for an existing destructible 2D game. Image 1 is the exact GEOMETRY/edit target (640x480 flat side-view game). Image 2 is STYLE REFERENCE: only use its RIGHT game scene. Replace Image 1's monotonous regular pink rectangle bricks with the right reference's beautiful gray-violet irregular stone blocks: varied rectangular and trapezoidal block sizes, chipped corners, dark recessed mortar seams, fractured rock plates, fine small fissures, broad restrained middle tones, thin lavender top bevel highlights, deep purple bottom planes, subtly warm reflected light near lava and subtle cyan reflected light near water/crystals. The stones should look intentionally pixel-painted and naturally weathered, not photorealistic and not a grid of identical bricks. Preserve exact silhouette and all holes in Image 1's terrain, unchanged pixel positions and scale; don't move or reshape ANY platforms. Exact geometry includes base shelf x0..140 y112..161 with sloping extension to x240 y188; middle shelf x208..404 y244..281; tall thin pillar around x396..451 y112..319; right shelf x456..639 y224..255; lower disconnected broken shelves y320..371; left pool bed y372..447; continuous bottom floor y432..447. Preserve all existing gameplay gaps and ladder passages. Keep overall scene exactly Image 1, including current locations of base, ladders, ore, sand, water, lava and shuttle. Styling and carved stone surface quality must closely match RIGHT image 2. Render ONLY the single game scene at 4:3, NO comparison layout, labels, captions or surrounding margin. Remove top HUD text, bottom toolbar, player, cursor and dialogs (plain dark top 32 and bottom 32 rows); these are drawn by RTL. The exported image will be used ONLY for the rock surface texture under the live collision material mask; it is not a mockup delivery or a prerecorded game frame. No watermark.
```

## 水晶图集源图

输入：references/concept_style_v05.png，右侧矿石风格参考。
输出：source/crystal_painted_v06.png。transparent_background=true，原始alpha保留。
硬件图集为32×32，透明区域回退为岩石表面；半透明颜色离线预混至矿石暗底。

```text
Use case: stylized-concept. Asset type: a SINGLE production pixel-art crystal sprite for a 2D side-view FPGA game, to be sampled at 32x32 pixels. The input is a STYLE REFERENCE, use its RIGHT game scene's cyan ore crystals only. Draw one compact, asymmetrical cluster of two or three angular turquoise crystals, clear large faceted planes, thick dark teal outer outline, tiny white specular gleam, cyan emissive edges. Aim for the polished right scene rather than a simple regular hexagon. Side view with flat orthographic camera, centered subject filling 80% of the square canvas, authentic crisp hand-painted pixel art with a readable silhouette at 32x32, no tiny noise. Genuinely transparent background, no square background, no floor/rock/base, no text, no watermark. The asset should have a subtle semitransparent cyan halo no wider than a few source pixels outside the solid cluster; alpha channel preserved. No other objects. Output a single square sprite, not an atlas, not a mockup.
```
