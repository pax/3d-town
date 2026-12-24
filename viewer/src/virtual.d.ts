declare module 'virtual:atlas' {
  export const TOWNS: unknown[];
  export const FACTS: Record<string, { size_m?: number | number[]; stats?: { buildings?: number; selections?: number } }>;
  export const PROJECTS: unknown[];
}
