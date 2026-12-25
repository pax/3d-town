# Report 147: Yogyakarta, details

The agent did items 1 to 3 and the models of item 4, then stood still from 21:50 to 01:00. The overseer stopped it, added the tests, built the release and wrote this report.

- **Crowns** (`viewer/src/crowns.ts`): each instanced crown gets its own turn, height, lightness and one of three shapes from a hash of its position. No byte more in the files. It works in every scene with instanced crowns. Look: much better; dense stands no longer read as equal balls.
- **Footways:** they were in the tiles, but the overview left them out. `overview_paths` in `town.yaml` keeps them. The overview grows from 2.95 to 3.21 MB gzip; the first view is about 4.46 MB (limit 4.5 MB). There is no room for more.
- **Terrain lines:** the grid of a flat area scene is now as quiet as that of a town.
- **Models:** Bangsal Kencana, Bangsal Siti Hinggil, the front of Gedung Agung (spec section 35.1). Photos of one side only: heights, post grids and rear sides are assumed. The choice of the outline of Bangsal Kencana is assumed too.
- **Not measured:** the frame time with and without crowns on the GPU. Not known: the number of Commons requests of the agent.
- Release: `work/brief-147/release-2/yogyakarta`, built from `ac22825`.
