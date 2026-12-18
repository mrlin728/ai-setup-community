---
name: creative-web-quality
description: Independently review high-end creative websites for original art direction, visual fidelity, interaction quality, accessibility, performance, responsive layout and 3D fallback behavior. Use before approving a premium website, brand experience, immersive site or cinematic product launch.
---

# Creative Web Quality

Review an actual preview against the approved brief and storyboard. The implementer must not be the independent reviewer. Different agents using one model provide separation of duties, not cross-model validation.

## Optional dependencies
Browser automation, GPU profiling tools and a second agent are optional. A human reviewer can use a local browser and its built-in tools. Record any review or device coverage that remains unavailable. Obtain permission before sharing screenshots or installing tooling.

## Evidence first
- Collect screenshots at representative desktop, tablet and mobile sizes, at least 1440px, 768px and 390px widths (adapt to the target audience); include hero, representative sections, interaction states and key conversion flows. Inspect actual rendered pages, not code alone.
- Exercise navigation, forms using safe fixtures, keyboard/focus, resizing, touch, reduced-motion mode, failed assets, GPU-disabled or static fallback, remount and mobile performance. Confirm no clipping, scroll trap, horizontal overflow, console errors, broken links, inaccessible primary controls or false brand claims.
- Verify asset provenance, licenses, copy, typography, layout and visual narrative. Do not treat resemblance to a popular website as quality or originality.
- Check animation intent, consistency, smoothness, interruptions, and cleanup. Profile request/frame and memory behavior where supported. Inspect heavy bundle and media costs and confirm lazy-loading and fallback. Use repeated runs under a documented device/network profile; distinguish synthetic laboratory measurements from real-user field data.
- Aim for good Core Web Vitals where measured: LCP <= 2.5 s, INP <= 200 ms, CLS <= 0.1 at the 75th percentile in field data. A local synthetic test is not field INP; report proxies and unavailable measurements honestly. Use project-specific resource budgets approved before implementation.

## Creative review rubric (0–5 each, evidence required)
1. Original concept and brand fit (not a template or imitation).
2. Typography, hierarchy and visual composition.
3. Narrative, proof and conversion clarity.
4. Motion/3D purpose, craftsmanship and consistency.
5. Responsive usability, accessibility and reduced-motion/fallback.
6. Technical reliability, performance, maintainability and asset rights.

Score each dimension with evidence and concrete defects. For a premium launch, target at least 4/5 in every dimension, with no blocker. Scores are qualitative, not awards or certification. A beautiful page that fails core navigation, accessibility, safety or fallback cannot pass. If motion/3D was unnecessary, assess restraint and the approved interaction plan rather than penalizing simplicity.

## Handoff and regression
- Provide a pass/revise/blocked recommendation, severity-ranked defects, screenshots with exact view/state, commands and results, measurement environment, known limitations and untested items. Never fabricate screenshots, metrics or browser runs.
- Request a bounded revision; retest fixed issues and the critical path. Save reusable, anonymized lessons in the group's reviewed memory process. Human approval is required for a final creative direction or production release.
