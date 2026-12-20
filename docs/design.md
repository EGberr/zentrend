# Design

One idea: **a shelf of everything Gen Z buys**. One object at a time, one flat saturated colour at a time, its name as large as the screen.

- **Colour**: nine sectors, nine grounds (`web/src/lib/worlds.ts`). A colour always means the same sector, on every page and in every chart. Black and white do the rest. A test checks that text stays readable on each ground.
- **Type**: Anybody, black weight, for names and figures; Instrument Sans for reading. The width axis of Anybody carries data: on the home page, the wider a category name, the faster public interest rises.
- **Objects**: 80 goods modelled in code with Three.js, with no downloaded model. They are lit like a product shoot, can be spun by hand, and are also rendered to pictures for lists.
- **Charts**: the form follows the question. A hundred dots for a share, a swarm for every trend at once, a dumbbell for young people against all ages, a map for countries, a force graph for brands and subjects.
- **Motion**: changing category floods the screen with its colour while the letters fall into place. Figures pin and scroll sideways, bars and dots draw when they enter the screen. GSAP and ScrollTrigger drive it, Lenis smooths the wheel.
- **Fallbacks**: without WebGL the poster shows a picture. Reduced motion removes scroll smoothing and choreography.

Steady 60 frames a second in Chrome on an Apple silicon Mac, at 1440 × 900 on a Retina display.
