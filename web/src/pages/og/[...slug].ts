// web/src/pages/og/[...slug].ts
// The Open Graph image of every generated page (ADR-0013 decision 2), drawn at
// build time by astro-og-canvas: 1200x630 PNG files at /og/<page path>.png
// (src/lib/pages.ts ogImagePath), each with the page's title and description.
// src/lib/og-image.ts says how one is drawn.
import type { APIRoute, GetStaticPaths } from "astro";

import { drawOgImage } from "@/lib/og-image";
import { ogImagePath, sitePages, type SitePage } from "@/lib/pages";

export const getStaticPaths = (() =>
  sitePages().map((page) => ({
    params: { slug: ogImagePath(page.path).slice("/og/".length) },
    props: { page },
  }))) satisfies GetStaticPaths;

export const GET: APIRoute<{ page: SitePage }> = async ({ props }) =>
  new Response(await drawOgImage(props.page), { headers: { "Content-Type": "image/png" } });
