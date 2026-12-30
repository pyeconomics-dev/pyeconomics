// web/src/lib/og-image.ts
// How a page's Open Graph image is drawn (src/pages/og/[...slug].ts): 1200x630,
// the title and description on the brand's dark ground beside the bell-curve
// mark. The font is Noto Sans from the installed @fontsource package and the
// mark is the repository's own file, so the build fetches nothing from the
// network. The library never fails on a font it lacks: it draws another weight,
// another family or an empty box. tests/unit/og-image.test.ts looks for those.
import { createRequire } from "node:module";
import { join } from "node:path";

import { generateOpenGraphImage } from "astro-og-canvas";

const require = createRequire(join(process.cwd(), "package.json"));
const MARK = join(process.cwd(), "..", "docs", "_static", "brand", "pyeconomics-avatar.png");

/** The brand's ground and accent (src/styles/global.css --brand-ink, --brand). */
const INK: [number, number, number] = [30, 30, 30];
const BRAND: [number, number, number] = [99, 193, 255];

/** The font file each text is drawn from. */
export const OG_FONT_FILES = {
  title: require.resolve("@fontsource/noto-sans/files/noto-sans-latin-700-normal.woff2"),
  description: require.resolve("@fontsource/noto-sans/files/noto-sans-latin-400-normal.woff2"),
};

/** How each text is set. */
export const OG_TEXT = {
  title: { families: ["Noto Sans"], weight: "Bold", size: 64, color: [255, 255, 255] },
  description: { families: ["Noto Sans"], weight: "Normal", size: 32, color: [220, 220, 220], lineHeight: 1.4 },
} satisfies NonNullable<Parameters<typeof generateOpenGraphImage>[0]["font"]>;

/** Draw one page's image, as a PNG. */
export function drawOgImage(
  page: { title: string; description: string },
  overrides: Partial<Parameters<typeof generateOpenGraphImage>[0]> = {},
): ReturnType<typeof generateOpenGraphImage> {
  return generateOpenGraphImage({
    title: page.title,
    description: page.description,
    bgGradient: [INK],
    border: { color: BRAND, width: 16, side: "inline-start" },
    padding: 64,
    logo: { path: MARK, size: [112] },
    fonts: [OG_FONT_FILES.description, OG_FONT_FILES.title],
    font: OG_TEXT,
    format: "PNG",
    ...overrides,
  });
}
