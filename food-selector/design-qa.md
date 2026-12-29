# Design QA

**Comparison target**

- Source visual truth: `/tmp/codex-remote-attachments/01a02780-14ff-7700-b0bd-ec0a0e989766/1AF93D82-432D-43FF-BF05-86B722F14DE7/1-照片-1.jpg` (resized display: 2752 × 3669 px).
- Intended implementation: `http://localhost:4173/` at desktop viewport.
- State: initial selection with three dishes and 100g each; search, category filters, add/remove, gram inputs, live totals, and dish detail are implemented.

**Findings**

- [P1] Browser-rendered comparison unavailable.
  Location: local preview capture.
  Evidence: the in-app browser connection timed out twice when opening the local preview, so no implementation screenshot or browser console evidence could be collected.
  Impact: visual parity and runtime interactions cannot be formally signed off.
  Fix: restore the local in-app browser connection, capture the desktop initial state, compare it with the provided source image, then test search, category filtering, add/remove, gram editing, and detail-card updates.

**Implementation checks completed**

- `npm run build` passed.
- `npm run test:sites` passed (4/4 tests).
- HTTP checks returned `200 OK` for `/`, `/dishes.json`, and `/images/西红柿炒鸡蛋.jpg`.
- The app uses the parsed food JSON and the workspace image directory via public asset links.

**Required fidelity surfaces**

- Fonts and typography: implemented with Noto Serif SC and DM Mono; browser rendering unverified.
- Spacing and layout rhythm: responsive desktop/two-column workbench implemented; browser rendering unverified.
- Colors and visual tokens: intentional redesign uses paper white, forest green, vermilion, and ochre; browser rendering unverified.
- Image quality and asset fidelity: uses local dish images; browser rendering and crop verification unverified.
- Copy and content: uses parsed Chinese dish, nutrition, traceability, and cooking data; static asset endpoint verified.

**Implementation checklist**

1. Restore in-app-browser local preview access.
2. Capture and compare the initial desktop state against the supplied food-selector reference.
3. Run interaction and console-error checks; resolve any P0-P2 findings.

final result: blocked
