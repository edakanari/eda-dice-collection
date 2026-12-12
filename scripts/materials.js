/** Original angle-dependent metallic finish. AGPL-3.0-or-later. */
export const SCALE_MATERIAL = "Eda_DragonScales";
export const FINISH_VERSION = "eda-dragon-scale-1";

export function processMaterial(dieType, material, appearance = {}) {
  if (material.name !== SCALE_MATERIAL) return;
  const settings = appearance.systemSettings ?? {};
  material.metalness = 1;
  // The embedded green ORM channel already contains the final 0.235 roughness.
  material.roughness = material.roughnessMap ? 1 : 0.235;
  if (material.isMeshPhysicalMaterial) {
    material.clearcoat = 0.16;
    material.clearcoatRoughness = 0.17;
    material.iridescence = 0.12;
    material.iridescenceIOR = 1.3;
    material.iridescenceThicknessRange = [310, 470];
  }
  material.userData.edaColourShift = Math.min(1, Math.max(0, Number(settings.colourShift ?? 1)));
  material.customProgramCacheKey = () => FINISH_VERSION;
}

export function beforeShaderCompile(shader, material) {
  if (material.name !== SCALE_MATERIAL) return;
  const anchor = "#include <lights_physical_fragment>";
  if (!shader.fragmentShader.includes(anchor)) {
    console.warn("Eda's Dragon Scale Dice: shader anchor unavailable; using the embedded metallic material.");
    return;
  }
  shader.uniforms.edaColourShift = { value: material.userData.edaColourShift ?? 1 };
  shader.fragmentShader = `uniform float edaColourShift;\n${shader.fragmentShader}`.replace(anchor, /* glsl */`
    // Face coordinates are present on every authored scale, even without a map.
    float edaX = 0.5;
    #ifdef USE_NORMALMAP
      edaX = vNormalMapUv.x;
    #endif
    float edaFacing = clamp(dot(normal, normalize(vViewPosition)), 0.0, 1.0);
    float edaPhase = clamp(0.11 + 0.90 * (1.0 - edaFacing)
      + 0.58 * edaX, 0.0, 1.0);
    // Linear RGB reflectance: sapphire -> cyan -> violet -> magenta.
    vec3 edaSapphire = vec3(0.009, 0.025, 0.23);
    vec3 edaCyan = vec3(0.004, 0.24, 0.48);
    vec3 edaViolet = vec3(0.12, 0.006, 0.28);
    vec3 edaMagenta = vec3(0.28, 0.006, 0.15);
    vec3 edaTint = mix(edaSapphire, edaCyan, smoothstep(0.12, 0.38, edaPhase));
    edaTint = mix(edaTint, edaViolet, smoothstep(0.38, 0.67, edaPhase));
    edaTint = mix(edaTint, edaMagenta, smoothstep(0.67, 0.96, edaPhase));
    diffuseColor.rgb = mix(diffuseColor.rgb, edaTint, edaColourShift);
    ${anchor}
  `);
}
