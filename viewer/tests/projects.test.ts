import { describe, expect, it } from 'vitest';
import text from '../../experiments/scene/site/index.json?raw';
import { readProjects } from '../src/projects';

describe('special projects', () => {
  const raw: unknown = JSON.parse(text);
  it('takes every entry of scene/index.json', () => {
    expect(readProjects(raw).map((p) => p.id)).toEqual((raw as { id: string }[]).map((p) => p.id));
    expect(readProjects(raw).length).toBeGreaterThan(4);
  });
  it('drops entries that are not safe to link, and a missing list', () => {
    expect(readProjects([{ id: 'a/../b', name: 'x', thumb: 'thumbs/a.webp' }, { id: 'a', name: 'x', thumb: 'https://example.org/a.webp' }, null])).toEqual([]);
    expect(readProjects(null)).toEqual([]);
  });
});
