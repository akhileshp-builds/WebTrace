# WebTrace Design System & Interactive Background

This document details WebTrace's **Orange, Black, and White** industrial UI design system and the **`SpiderNetBackground`** interactive node network component.

---

## 1. Color System & Design Tokens

Inspired by Teenage Engineering, Nothing OS, and Swiss industrial UI, the interface pairs deep obsidian surfaces with crisp monochrome typography and **International Signal Orange (`#FF5500`)** accents.

### Backgrounds & Surfaces
| Token | Hex | Usage |
| :--- | :--- | :--- |
| Primary Canvas | `#09090B` | Main application background (`body`, `App.jsx`) |
| Secondary Surface | `#121215` | Cards, panels, modals, secondary buttons |
| Elevated / Hover Surface | `#1A1A1E` | Interactive hover states, elevated containers |
| Input / Search Background | `#0E0E11` | Search bar, form inputs, recessed metadata wells |
| Dot Grid Accent | `#1F1F24` | Subtle architectural background dot grid (`wt-grid-bg`) |

### Borders & Dividers
| Token | Value | Usage |
| :--- | :--- | :--- |
| Default Hairline Border | `#242429` | `1px solid` borders on cards, buttons, and badges |
| Nav / Footer Hairline | `#1E1E22` | `1px solid` top/bottom dividers on header and footer |
| Input Border | `#27272A` | Default search bar and input field border |
| Focus / Active Border | `#FF5500` / `#FFFFFF` | Focus states and selected items |

### Typography & Foreground
| Token | Hex | Usage |
| :--- | :--- | :--- |
| Primary Text & Headings | `#FFFFFF` | Headings, active labels, primary values |
| Secondary / Body Text | `#A1A1AA` | Descriptions, body copy, navigation links |
| Muted / Metadata | `#63636E` | Placeholders, timestamps, secondary metadata |

### Signature Signal Orange Accent
| Token | Value | Usage |
| :--- | :--- | :--- |
| Primary Accent | `#FF5500` | Primary CTAs, active tabs, brand highlights, icons |
| Hover State | `#FF6A1A` | Primary button hover state |
| Active / Pressed State | `#E04800` | Primary button pressed state |
| Subtle Accent Tint | `rgba(255, 85, 0, 0.12)` | Active nav pills, badges, status tints (`1px solid rgba(255, 85, 0, 0.3)`) |
| Focus Ring | `0 0 0 3px rgba(255, 85, 0, 0.15)` | Search bar and input focus halo |
| Primary Button Glow | `0 4px 20px rgba(255, 85, 0, 0.25)` | Subtle hover elevation on primary CTAs |

### Source Files
- Tailwind theme extensions: `frontend/tailwind.config.js`
- CSS variables & dot-grid pattern: `frontend/src/index.css`
- Root body styling: `frontend/index.html`
- Provider badge & chart palette: `frontend/src/utils/formatUtils.js`, `frontend/src/components/dashboard/EvolutionCharts.jsx`

---

## 2. SpiderNetBackground (`SpiderNetBackground.jsx`)

Located at `frontend/src/components/common/SpiderNetBackground.jsx` and mounted globally behind the application shell in `frontend/src/App.jsx`.

### Visual Behavior
1. **Stealth Default State**:
   - Renders `65–90` floating nodes (scaled by viewport width: `65` on mobile, `78` on tablet, `90` on desktop) across the `#09090B` canvas.
   - Default nodes are `1.5px` in `#1F1F24`, connected by `rgba(255, 255, 255, 0.04)` hairline edges when within `150px`.
   - Nodes drift at a calm `0.15px/frame` with seamless viewport wraparound.

2. **Cursor Spotlight Illumination (Hover-Only Orange Reveal)**:
   - Tracks pointer coordinates globally via `window` `mousemove`, `mouseleave`, and `blur` listeners so the network reacts even while hovering over cards, inputs, or buttons.
   - Creates a `250px` radial spotlight around the cursor with smooth lerp interpolation.
   - Within the spotlight, edges and nodes illuminate in Signal Orange (`#FF5500`) with distance-based alpha falloff (up to `0.65` on edges, `0.85` on nodes, plus `0.9px` `#FFFFFF` center pinpoints within `90px`).
   - When the cursor leaves the window, the orange highlight smoothly fades back to `0`.

3. **Magnetic Silk Threads**:
   - Draws temporary `0.85px` Signal Orange threads directly from the cursor to any node within `160px`, with alpha falloff based on distance.

### Performance & Layering
- **Retina / 4K Sharpness**: Scales `<canvas>` backing store by `Math.min(window.devicePixelRatio || 1, 2)` and applies `ctx.setTransform(dpr, 0, 0, dpr, 0, 0)`.
- **Non-Blocking Layering**: Positioned with `fixed inset-0 z-0 pointer-events-none` and `aria-hidden="true"`, while the main UI sits in `relative z-10`.
- **Lifecycle**: Runs via `requestAnimationFrame` with debounced resize handling (`150ms`) and full listener/animation cleanup on unmount.
