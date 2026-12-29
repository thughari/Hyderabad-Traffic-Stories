# Hyderabad Rush Hour — 12 Real-Time Graphics Techniques Report

**Engine:** Godot 4.8 (`renderer/rendering_method = "mobile"`, Vulkan 1.4.325)  
**GPU:** NVIDIA GeForce GTX 1650  
**Validation Scenes:** `res://scenes/GraphicsTest.tscn` (isolated showcase) & `res://scenes/Main.tscn` (full Gachibowli world)

| # | Technique | Implementation in Project | Renderer Note / Honest Limitation |
|---|-----------|---------------------------|-----------------------------------|
| 1 | **PBR Materials** | `StandardMaterial3D` with albedo, roughness, metallic & emission presets across asphalt, concrete, brick, glass IT towers, soil, bark, granite, chrome, gold, and painted vehicles | Blender is not installed on this machine; procedural textures generated in Python `Pillow`/`numpy` + CC0 Poly Haven scans |
| 2 | **Normal Mapping** | Tangent-space normal maps on `PlaneMesh` ground (`deccan_ground_normal.png`), wet test asphalt (`asphalt_02/normal.png`), and rippled planar water | `trimesh`-exported `bark`/`granite` meshes omit vertex tangents, so normal maps stay disabled on those meshes to prevent Vulkan warnings |
| 3 | **Alpha Mapping** | Alpha-scissor cutout (`foliage_wind.gdshader`, `alpha_cut = 0.38`) on 1,088 branching trees, 627 shrubs & 1,584 grass tufts + alpha-blended tinted glass panel in `GraphicsTest.tscn` | Shadows preserve crisp dappled leaf silhouettes |
| 4 | **Shadow Mapping** | `DirectionalLight3D` **2-split CSM** (`High`/`Medium`), **4-split CSM** (`Ultra`), tuned bias (`0.045`) & normal bias (`1.25`), dynamic `SpotLight3D` scooter headlight, `OmniLight3D` beacons | Disabled automatically on `Low`/`Mobile` presets |
| 5 | **Image-Based Lighting (IBL)** | Analytical HDR morning sky (`RADIANCE_SIZE_128/256`) + live `ReflectionProbe` along Gachibowli arterial & inside `GraphicsTest.tscn` | Glass IT towers visibly reflect real buses & skyline |
| 6 | **Emissive Materials** | HDR emission (`> 1.5–4.5`) on traffic signals (`3.2`), Police Van beacons (`4.2`), streetlights (`1.6`), scooter headlamp/taillamp (`2.4–2.6`), and `GraphicsTest` orbs (`4.2` + real `OmniLight3D`) | Drives native HDR bloom |
| 7 | **Planar Reflections** | **TRUE mirrored `SubViewport` + `Camera3D`** (`scripts/PlanarReflector.gd` + `shaders/planar_water.gdshader`) sharing main `World3D`, ripple normal distortion & Fresnel blend | Distance-culled beyond `165 m` (`256 px` High / `512 px` Ultra) for smooth FPS |
| 8 | **GPU Particles** | `GPUParticles3D` (`scripts/GraphicsParticles.gd`): floating morning pollen/dust motes, falling leaves, rising chai kettle steam, speed-reactive tire dust plume | Scaled via `amount_ratio` in `GraphicsSettings.gd` |
| 9 | **Clearcoat Materials** | Native `StandardMaterial3D` `clearcoat_enabled = true` (`0.78–0.85`, roughness `0.14–0.16`) on scooter body/helmet/visor, autos, cars, buses & test red sphere | Applied cleanly to painted panels only (skipping rubber/tires) |
| 10 | **Volumetric Lighting** | Custom additive Fresnel depth-faded god-ray shafts (`shaders/volumetric_shaft.gdshader`) + atmospheric fog | Honest limitation: Godot's 3D froxel `volumetric_fog_enabled` requires `Forward+` (unavailable in `Mobile`), so custom shafts are used |
| 11 | **HDR Bloom** | Native `env.glow_enabled = true`, normalized, `glow_hdr_threshold = 1.15`, multi-mip levels `1–4`, `ADDITIVE` blend, ACES tone mapping (`exposure = 0.80`) | Toggleable per preset (`Low`/`Mobile` off) |
| 12 | **Motion Blur** | Custom speed- & camera-turn-reactive radial edge blur (`shaders/motion_blur.gdshader`) | Honest limitation: Godot `Mobile` lacks per-object velocity buffers; uses crisp center-preserving radial screen blur |

## Visual QA Screenshots
- `reports/qa_gfx_1_test_scene.png` — All 12 techniques together (`GraphicsTest.tscn`)
- `reports/qa_gfx_2_game_high.png` — Live Gachibowli arterial (`Main.tscn`)
- `reports/qa_gfx_3_planar_pool.png` — Glass IT tower reflecting real bus/sky via `ReflectionProbe`
