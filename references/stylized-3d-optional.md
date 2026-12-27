# Optional Stylized 3D World Mode (User-Controlled)

**Default is OFF (`"mode_3d": false`).** Use this mode ONLY when the user explicitly asks for 3D worlds or 3D setpieces (wireframe reveals, glowing server monoliths, dotted globes, 3D architecture). If the user did not ask for 3D, stay in the core `painter.py` + VRM pipeline.

## Philosophy
- **Stylized, never photorealistic:** Use 3D for depth, continuous perspective, camera movement, and cohesive lighting — then finish with stylized toon/cel or painterly shading, rim light, fog, and `painter.finish()` so it stays unmistakably artistic and unique.
- **CPU-accessible by default:** Everything here runs on **any machine** via Three.js + headless Chromium (`--use-angle=swiftshader`) or Blender EEVEE/CPU — no dedicated GPU required, while automatically accelerating if a GPU is present.

## The 8 Stylized 3D Techniques
Use these together when `mode_3d` is enabled (never bolt on unlit flat boxes):

1. **Procedural modeling:** Generate architecture, tunnels, temples, bridges, and landscapes in code (Three.js `BufferGeometry` or Blender Python) with clean silhouettes and bevels.
2. **Stylized PBR / toon materials:** Use roughness + subtle normal variation with restrained colour families (one family per shot + one accent, matching `camera-light.md`) — avoid noisy photorealistic photo textures.
3. **Instancing (`InstancedMesh`):** Render hundreds/thousands of repeated lanterns, diyas, server LEDs, trees, or crowd figures in a single draw call so CPU/SwiftShader stays fast.
4. **Shadow mapping:** One primary directional/spot light casting crisp soft-edged shadows onto floors and walls (matching the VRM actor's `painter.person()` light direction!).
5. **Stylized water shader:** Animated vertex/normal ripples + Fresnel reflections + glowing light-glint path over lakes/rivers.
6. **Emissive lighting:** Self-illuminated lanterns, doors, server nodes, screens, and accents driving the scene's mood.
7. **Particle systems:** Subtle drifting embers, mist motes, rain, snow, or network sparks moving continuously so no frame ever feels static.
8. **Bloom & color grading:** Selective bloom on emissive highlights + filmic tone-mapping + vignette + subtle film grain (passed through the same consistent finish across all shots).

## Character Integration
Always keep characters unified with the 3D world: render VRM + CMU mocap actors (`render_characters.py`) with matching camera FOV/angle and relight them from the same main light vector so their movement is natural and continuous (never disconnected 2D cutouts).
