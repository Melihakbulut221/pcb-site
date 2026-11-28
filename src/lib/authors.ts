import type { CollectionEntry } from 'astro:content';
import { site } from '../site.config';

export interface Author { name: string; github?: string; url?: string; id: string }

/** The author of a project; projects without one belong to the site owner. */
export function authorOf(p: CollectionEntry<'projects'>): Author {
  const a = p.data.author ?? site.owner;
  const id = (a.github ?? a.name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return { ...a, id };
}

export const licenseOf = (p: CollectionEntry<'projects'>) => p.data.license ?? site.defaultLicense;
