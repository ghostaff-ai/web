/// <reference types="node" />
// The originals at /ghosts/<name>.png, where they were served until 2026-12-23: the site itself shows small copies
// (components/Ghost.astro), but another page, a mail or a search engine may still point here.
import { readFile } from 'node:fs/promises';
import type { APIRoute, GetStaticPaths } from 'astro';
import { ghosts } from '../../assets/ghosts';

export const getStaticPaths: GetStaticPaths = () => Object.keys(ghosts).map((name) => ({ params: { name } }));

export const GET: APIRoute = async ({ params }) =>
  new Response(await readFile(`src/assets/ghosts/${params.name}.png`), { headers: { 'Content-Type': 'image/png' } });
