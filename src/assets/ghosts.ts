import type { ImageMetadata } from 'astro';

/** The ghosts' originals by name (`base`, `finanzas`…). Shown through components/Ghost.astro. */
export const ghosts: Record<string, ImageMetadata> = Object.fromEntries(
  Object.entries(import.meta.glob<ImageMetadata>('./ghosts/*.png', { eager: true, import: 'default' })).map(([path, image]) => [
    path.slice('./ghosts/'.length, -'.png'.length),
    image,
  ]),
);
