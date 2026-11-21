// Dice Mockup — paints the universal DSN face-template mockups onto the real 3D dice
// so we can SEE whether the drawn face-polygon outline (taken from dsn-face-uv.json)
// lands exactly on each physical face edge. The colorset uses a bright `edge` colour
// for the bevel/chamfer so the true face boundary is visible to compare against the
// black outline baked into each texture.
const MODULE_ID = "dice-mockup";
const TEX = `modules/${MODULE_ID}/textures`;
const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

Hooks.once("diceSoNiceReady", (dice3d) => {
  dice3d.addSystem({ id: "dice-mockup", name: "Dice Mockup" }, "preferred");

  dice3d.addColorset(
    {
      name: "dice-mockup",
      description: "Face-template fit check",
      category: "Mockup",
      foreground: "#555555",
      background: "#f2f2f2", // shows through the transparent parts of each template
      edge: "#ff0044",       // bright bevel/chamfer = the REAL face boundary to compare to
      outline: "#ff0044",
      material: "stone",   // never "plastic" (standing preference for all dice)
      font: "Arial"
    },
    "preferred"
  );

  // Single-image-per-face dice: labels[i] = the sliced template cell for face value i+1.
  const reg = (type, shape, faces) =>
    dice3d.addDicePreset(
      {
        type,
        system: "dice-mockup",
        colorset: "dice-mockup",
        labels: range(1, faces).map((n) => `${TEX}/${type}f${n}.webp`)
      },
      shape
    );

  reg("d2", "d2", 2);
  reg("d6", "d6", 6);
  reg("d8", "d8", 8);
  reg("d10", "d10", 10);
  reg("d12", "d12", 12);
  reg("d20", "d20", 20);

  // d4 — tetrahedron faces carry 3 numerals; use the full per-face triangular art via
  // `backgrounds` (drawn across the whole cell). `labels` must still be present, so pass
  // transparent placeholders.
  dice3d.addDicePreset(
    {
      type: "d4",
      system: "dice-mockup",
      colorset: "dice-mockup",
      labels: range(1, 4).map(() => `${TEX}/blank.webp`),
      backgrounds: {
        labels: range(1, 4).map((n) => `${TEX}/d4f${n}.webp`)
      }
    },
    "d4"
  );
});
