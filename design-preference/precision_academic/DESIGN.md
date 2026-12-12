---
name: Precision Academic
colors:
  surface: '#faf8ff'
  surface-dim: '#d2d9f4'
  surface-bright: '#faf8ff'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f2f3ff'
  surface-container: '#eaedff'
  surface-container-high: '#e2e7ff'
  surface-container-highest: '#dae2fd'
  on-surface: '#131b2e'
  on-surface-variant: '#464555'
  inverse-surface: '#283044'
  inverse-on-surface: '#eef0ff'
  outline: '#777587'
  outline-variant: '#c7c4d8'
  surface-tint: '#4d44e3'
  primary: '#3525cd'
  on-primary: '#ffffff'
  primary-container: '#4f46e5'
  on-primary-container: '#dad7ff'
  inverse-primary: '#c3c0ff'
  secondary: '#544fc0'
  on-secondary: '#ffffff'
  secondary-container: '#8f8bff'
  on-secondary-container: '#231791'
  tertiary: '#7e3000'
  on-tertiary: '#ffffff'
  tertiary-container: '#a44100'
  on-tertiary-container: '#ffd2be'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e2dfff'
  primary-fixed-dim: '#c3c0ff'
  on-primary-fixed: '#0f0069'
  on-primary-fixed-variant: '#3323cc'
  secondary-fixed: '#e2dfff'
  secondary-fixed-dim: '#c3c0ff'
  on-secondary-fixed: '#0f0069'
  on-secondary-fixed-variant: '#3b35a7'
  tertiary-fixed: '#ffdbcc'
  tertiary-fixed-dim: '#ffb695'
  on-tertiary-fixed: '#351000'
  on-tertiary-fixed-variant: '#7b2f00'
  background: '#faf8ff'
  on-background: '#131b2e'
  surface-variant: '#dae2fd'
typography:
  headline-lg:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.025em
  headline-lg-mobile:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.02em
  headline-sm:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
    letterSpacing: -0.015em
  title-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  title-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.01em
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  label-lg:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
  label-md:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Inter
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.04em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1.25rem
  margin: 1.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2rem
---

## Brand & Style

This design system establishes a clean, minimal, enterprise SaaS aesthetic tailored for Edu.AI, an AI-powered student performance prediction and academic analytics platform. Inspired by Linear and Stripe, the interface prioritizes clarity, data density, and effortless scannability for academic administrators, advisors, and institutional analysts.

The emotional response is one of calm authority, precision, and trust. By stripping away decorative clutter—avoiding excessive gradients, glassmorphism, or large illustrations—the design system keeps the focus squarely on student outcomes, predictive risk indicators, and actionable institutional metrics.

The visual language combines **Minimalism** with **Corporate / Modern** structure:
- **Crisp Hierarchy:** High-contrast typography and generous whitespace separate analytical modules without visual noise.
- **Structured Restraint:** Subtle 1px borders (`#E2E8F0`) and soft, diffused shadows define boundaries cleanly.
- **Iconography:** Lucide-style 1.5px stroke outline icons reinforce a technical, lightweight, and consistent visual rhythm.

## Colors

The palette is anchored in a high-clarity light mode default, pairing a cool slate canvas with crisp white surfaces and an authoritative indigo primary accent.

- **Canvas & Surfaces:** Use `#F8FAFC` for the primary application background and `#FFFFFF` for elevated cards, tables, and modal surfaces. Subtle structural separation is achieved with `#E2E8F0` for 1px borders and dividers.
- **Primary & Interactive:** `#4F46E5` serves as the primary action color for key CTAs, active navigation states, and primary data series. `#3730A3` is reserved for hover/active states on primary controls and high-emphasis accents.
- **Typography:** `#0F172A` provides high-contrast legibility for headings, primary metrics, and body copy. `#64748B` is used for secondary labels, metadata, table headers, and axis ticks.
- **Semantic & Predictive Status:**
  - **Success (`#16A34A`):** On-track student performance, positive grade trajectories, and completed interventions.
  - **Warning (`#D97706`):** Moderate risk indicators, attendance dips, and pending advisor reviews.
  - **Danger (`#DC2626`):** High-risk dropout/failure predictions, critical alerts, and missed milestones.
- **Data Visualization:** Use `#4F46E5` as the primary series, supported by semantic colors (`#16A34A`, `#D97706`, `#DC2626`) for risk-stratified charts, and `#94A3B8` or `#CBD5E1` for baseline/historical comparisons.

## Typography

**Inter** is used exclusively across all typographic roles to maintain a unified, systematic, and utilitarian aesthetic.

- **Crisp Heading Hierarchy:** Headlines use semibold (`600`) weights with tight negative letter-spacing (`-0.015em` to `-0.025em`) to create compact, authoritative page titles and section headers.
- **Tabular Numbers (`tabular-nums`):** All analytical metrics, KPIs, GPA figures, percentage probabilities, and table columns must apply `font-variant-numeric: tabular-nums` to ensure vertical alignment and effortless scanning across rows and live-updating dashboards.
- **Responsive Scaling:** On mobile viewports, `headline-lg` steps down to `headline-lg-mobile` (`24px`) while body and label sizes remain consistent to preserve data legibility.

## Layout & Spacing

The layout uses a **12-column fluid grid** designed to maximize screen real estate for complex analytics dashboards while maintaining comfortable breathing room.

- **Grid & Rhythm:** Desktop viewports (`>= 1024px`) feature a persistent collapsible left navigation rail (`240px` expanded, `64px` collapsed) alongside a fluid main content area with `1.25rem` (`20px`) gutters and `1.5rem` (`24px`) outer margins.
- **Responsive Adaptation:**
  - **Desktop (`>= 1024px`):** 12-column grid; KPI summary cards typically span 3 or 4 columns, while primary prediction charts and student data tables span 8 or 12 columns.
  - **Tablet (`768px - 1023px`):** 8-column grid; navigation rail collapses to a compact icon bar or top drawer; KPI cards reflow into 2-column rows.
  - **Mobile (`< 768px`):** 4-column grid with `1rem` (`16px`) outer margins; all dashboard modules stack vertically (`4` columns) with horizontal scrolling enabled for dense data tables.
- **Component Spacing:** Use `space-xs` (`4px`) and `space-sm` (`8px`) for tight inline groupings (icon-to-label, badge padding), `space-md` (`16px`) for standard card internal padding and form field gaps, and `space-lg` (`24px`) to `space-xl` (`32px`) for separating major dashboard sections.

## Elevation & Depth

Visual hierarchy is achieved through a combination of **Low-contrast outlines** and **Ambient shadows**, avoiding heavy drop shadows or translucent glass effects.

- **Base Surfaces:** Primary cards, data containers, and table wrappers sit on `#FFFFFF` over the `#F8FAFC` canvas, defined by a crisp `1px solid #E2E8F0` border.
- **Soft Shadows:** Interactive cards and elevated containers use a subtle, diffused ambient shadow (`0 1px 2px 0 rgba(15, 23, 42, 0.05)`) to lift them gently off the canvas without creating visual heaviness.
- **Floating Overlays:** Dropdown menus, popovers, and modals use a slightly stronger, multi-layered shadow (`0 4px 12px -2px rgba(15, 23, 42, 0.08), 0 2px 4px -2px rgba(15, 23, 42, 0.04)`) paired with a `1px solid #E2E8F0` border to ensure clear separation from underlying data.

## Shapes

The shape language is **Rounded** (`0.5rem` / `8px` base), delivering a modern, approachable, yet structured enterprise feel.

- **Standard Controls (`8px` / `0.5rem`):** Buttons, input fields, select dropdowns, and compact inline containers use `8px` border-radius.
- **Cards & Modals (`12px` / `0.75rem`):** Dashboard cards, data visualization containers, and modal dialogs use `12px` border-radius to frame analytical content cleanly.
- **Badges & Chips (`9999px` / Pill or `6px`):** Status pills (e.g., "High Risk", "On Track") use full pill rounding (`9999px`) for quick visual distinction, while filter tags and keyboard shortcut hints use `6px` rounding.

## Components

All components adhere to the `#E2E8F0` 1px border discipline, `Inter` typography, and Lucide-style 1.5px outline icons.

- **Buttons:**
  - *Primary:* `#4F46E5` background, `#FFFFFF` text, `8px` radius, `label-lg` typography. Hover shifts to `#3730A3`.
  - *Secondary:* `#FFFFFF` background, `1px solid #E2E8F0` border, `#0F172A` text, `8px` radius. Hover shifts background to `#F8FAFC`.
  - *Ghost:* Transparent background, `#64748B` text; hover reveals `#F1F5F9` background and `#0F172A` text.
- **Cards:** `#FFFFFF` background, `1px solid #E2E8F0` border, `12px` radius, `space-md` (`16px`) or `space-lg` (`24px`) internal padding, and soft ambient shadow.
- **Chips & Status Badges:** Compact `label-md` pills with `10%` opacity tinted backgrounds and high-contrast semantic text (e.g., `#16A34A` text on `#DCFCE7` for On Track; `#D97706` on `#FEF3C7` for At Risk; `#DC2626` on `#FEE2E2` for Critical).
- **Input Fields:** `#FFFFFF` background, `1px solid #E2E8F0` border, `8px` radius, `36px`–`40px` height. Focus state applies a `2px` `#4F46E5` ring at `20%` opacity with a `#4F46E5` border.
- **Checkboxes & Radio Buttons:** `16px` size, `1px solid #CBD5E1` border, `4px` radius for checkboxes. Checked state fills with `#4F46E5` and crisp white checkmark/dot.
- **Lists & Data Tables:** Clean horizontal `1px solid #E2E8F0` row dividers, `#F8FAFC` sticky table headers with `label-sm` uppercase `#64748B` text, and `tabular-nums` on all numeric columns. Hovering a row highlights it with `#F8FAFC`.
- **Data Visualization:** Clean, flat-styled charts (line, area, bar) with `1px` dashed `#E2E8F0` gridlines, `#64748B` axis labels, and crisp `#FFFFFF` tooltips with `1px solid #E2E8F0` borders and soft shadows.