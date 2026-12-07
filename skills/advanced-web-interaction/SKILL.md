---
name: advanced-web-interaction
description: Engineer premium interactive websites with purposeful motion, scroll storytelling, GSAP, Motion, Three.js, React Three Fiber, WebGL or WebGPU and optimized 3D assets. Use for cinematic landing pages, product viewers, branded motion, shaders, parallax and accessible visual interactions.
---

# Advanced Web Interaction

## Select the simplest adequate technology
- Start from the approved creative storyboard, semantic HTML, responsive layout and working navigation. Preserve the site's framework; do not install libraries just to demonstrate capability.
- Use CSS transforms/transitions or Web Animations for simple feedback. Choose Motion for component/presence/layout transitions in React when suitable. Choose GSAP for coordinated timelines, scroll storytelling or precision sequencing; use native scrolling unless the requirement warrants a compatible scroll controller.
- Choose Three.js or React Three Fiber for real 3D product scenes, cameras, lighting, materials and spatial interactions. Consider shaders, WebGPU or postprocessing only when the experience demonstrably needs them and the target browsers support them. Use Lottie or image/video sequences for simpler visual storytelling when cheaper and accessible.
- Check local package versions, official docs, compatible peer dependencies and licenses before implementing. Dependency installation, external rendering, model generation or paid assets need authorization as required. Never auto-install system software or access secrets.

## Motion implementation
- Define an interaction contract: trigger, keyframes, timing/easing, state, scroll behavior, touch/keyboard equivalent, reduced-motion treatment and exit cleanup.
- Prefer transform/opacity; avoid layout thrashing and scroll hijacking. Render content visible without animation; never delay navigation or calls to action behind a timeline.
- Scope GSAP contexts and ScrollTriggers to mounted components; clean up animations, listeners, observers, timers and frame callbacks on transitions/unmount. Use responsive media conditions; avoid duplicate triggers during resizing or hydration.
- Preserve focus, native scrolling and meaningful reading order. Respect prefers-reduced-motion (no essential movement, disable expensive/parallax effects), support touch and provide controls for any nonessential sustained motion. Avoid flashing.

## 3D implementation
- Prototype a representative scene before scaling: camera, lighting, materials, geometry, controls, fallback and target device. Use an original or authorized model; document asset authorship and license.
- Prefer appropriately optimized glTF/GLB; compress meshes/textures when justified, use LOD/instancing for repeated geometry, cap device pixel ratio and adapt quality to device capability. Keep text and primary controls in accessible DOM, not solely in canvas.
- Lazy-load heavy modules and assets; reserve canvas dimensions; use a fast poster/static fallback on low-end devices, no GPU, loading failure, context loss, or reduced motion. Avoid blocking the initial meaningful content.
- Render on demand for static scenes, pause offscreen/hidden loops, profile mobile and desktop, dispose geometries/materials/textures/render targets and remove page-owned listeners on unmount; avoid disposing shared assets still in use.
- Test loading/error states, resizing, orientation, touch, keyboard, navigation/unmount/remount, reduced motion and WebGL unavailable. Never silently mark untested GPU features as passed.

## Delivery
Record dependency choices, actual performance budget and measurements, scene asset sizes, screenshots/video where possible, browser/device coverage, fallback behavior and tests. Deliver a preview, not production deployment without authorization. Read `references/official-docs.md` for technology-specific documentation and coordinate with the independent `creative-web-quality` reviewer.
