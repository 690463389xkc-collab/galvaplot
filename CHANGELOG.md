# Changelog

## 0.5.3 (2026-12-25)

- New bar between the options and the preview: drag it down for a higher "图下方注释" box (all lines visible) and up for a larger preview (the options are then covered row by row). When the preview cannot get smaller, the window gets higher. The height of the box is kept for the next start; double-click the bar for the default.
- Axis ranges are now kept separately for each figure type. Before, one range was used for all, so a range typed for the charge/discharge curves (e.g. 0–4000 mAh/g) also applied to voltage–time and dQ/dV and could leave them empty, also in "一键导出全部". Existing ranges are kept for the figure type that was open last.
- Fix: "X 范围" / "Y 范围" did nothing for the cycling figure. X now applies to all its sub-plots; Y is set per metric (choose the sub-plot in front of the Y fields), because capacity and efficiency have different units.
- Fix: in a narrow window the bar between the file list and the plot could not be dragged, because both columns were already at their smallest width. The right column can now get narrower, and when that is not enough dragging the bar makes the window wider (to the right, at the screen edge to the left).
- Fix: in a small window the bottom of the preview (legend, note under the figure) was cut off, because Qt ignored the height of the wrapped notes when it worked out the smallest window. The preview is now always scaled to the space it has, and the window cannot get smaller than its contents. Notes longer than 5 lines are shortened (whole text in the tooltip). Saved and copied figures were never affected.
- While a bar is dragged the preview is scaled at once, so it is never cut off.
- Fix: the text under "把电池数据文件拖到这里" was cut off at the top and bottom when it needed an extra line.

## 0.5.2 (2026-12-16)

- File list: the "显示" column header is now a check box. Click it to show all files; when all are shown, click it to hide all. It shows a dash when only some files are shown.
- The bar between the file list and the plot is now visible (blue while hovered) so it is clear it can be dragged to change the widths of the two columns. The widths are kept for the next start; double-click the bar for the default widths.
- Fix (Windows installer): Setup refused to run on Windows 11 on Arm (e.g. Parallels on Apple-silicon Macs, Snapdragon laptops) with "This program does not support the version of Windows your computer is running". It now installs there; the app runs under x64 emulation. Checked with 0.5.1 in Parallels (Windows 11 Arm): the portable build's self-test passes and Origin 2021 export works.

## 0.5.1 (2026-12-14)

- Fix (drawing): curves are thinned to ~4000 points before drawing, spread along the curve's length. With noisy cycling (e.g. Na‖Na cells with large voltage jitter) almost all points went to the noise, and a long smooth stretch such as the opening rest got one point, so it was drawn as a straight line from t=0 to the first cycling point. Half of the points are now spread evenly along x. On 203 local files the largest straight segment not in the data went from 20% of the time axis to 0.1%. Data, Excel export and calculations were never affected.

## 0.5.0 (2026-12-13)

- Fix: when a cycle has two steps of the same kind with a rest between them (e.g. discharge to 3.4 V, rest, discharge on to 2 V), LAND keeps counting capacity in the second step instead of starting again at 0. GalvaPlot added the first step's capacity a second time, so the curve jumped along a straight line after the rest and the cycle capacity, energy and CE were too large. A step whose capacity continues from the previous step is now counted from 0. Checked on 229 local LAND/Neware files: only 7 changed, all in cycles like this (mostly CC charge split in two steps); everything else is identical.
- Auto legend: a legend that covers a short piece of a curve now stays inside the plot; it moves below the plot only when it covers more than about a third of its width.
- Windows with Origin 2021 or newer: "导出到 Origin…" writes the figure as an Origin project (.opju) with the data, colours, line styles, axis ranges and legend.

## 0.4.1 (2026-12-01)

- Fix: the cycle fields (充放电曲线, 电压–时间, dQ/dV) silently kept only the first 30 cycles, so e.g. "1-48" stopped at cycle 30 with nothing said. All cycles asked for are now drawn (cycle numbers above 100000 are ignored as typos). Cycles that none of the loaded cells has are left out and named under the figure ("所有电池都没有这些圈：第 41–48 圈"), so colours and the legend run up to the last cycle that has data.

## 0.4.0 (2026-11-22)

- Voltage vs time for chosen cycles: a "圈数" field on the 电压–时间 tab (empty = whole test, as before). "时间起点" sets the time axis: each cycle from zero (cycles overlaid for comparison), joined from the first chosen cycle, or test time. New arrangement "每圈一个子图" (one panel per cycle, cells compared). A cycle includes its rest steps.
- LAND `.cex`: the active-material mass entered in LAND (file header, offset 0x1C, float32 in g; 0 = not entered) is read and fills the "质量 mg" column unless the user typed a value. Checked on 143 local files: 81 have a mass; in 75 of the 76 with charge/discharge steps, set current ÷ mass is exactly the test plan's 100 or 500 mA/g (apart from a few extra fixed 0.25 mA steps); in the remaining one the set current matches a different mass (probably edited after programming). The 62 files without a mass are mostly symmetric cells.

## 0.3.2 (2026-11-22)

- Fix (Windows in-app update): Setup was started while the app was still quitting; when Restart Manager could not close it, the silent Setup answered its own "could not close applications" question with Abort and rolled back, so the app closed without updating (seen in the CI drill, depending on timing). Setup now waits up to 15 s for GalvaPlot.exe to exit when run silently and force-closes it otherwise (`CloseApplications=force`); the app also passes `/FORCECLOSEAPPLICATIONS`. This also fixes updates started from 0.3.0 / 0.3.1, because the new Setup does the waiting.
- CI: the in-app update drills now install the package just built (`GALVAPLOT_UPDATE_FILE`, same code path as a real update), on Windows twice, and block the release if they fail; "Installation process succeeded" is matched case-sensitively (it used to match "Uninstallation process succeeded" after a rollback).

## 0.3.1 (2026-11-22)

- "保存图片…" (and "保存此子图…") can write EPS. Fonts are embedded as TrueType (Type 42, text stays editable), like in PDF.
- Fix: PDF (since 0.1.0) and EPS with Chinese text on macOS. The Chinese font there (PingFang) has CFF outlines, which cannot be embedded as TrueType: macOS Preview still showed the text, but Ghostscript (and likely Acrobat / Illustrator) showed missing glyphs, and EPS did not open at all. Such figures now embed their fonts as Type 3. Figures without Chinese text, and PDFs on Windows (Microsoft YaHei has TrueType outlines), keep Type 42.
- EPS uses Type 42 only for fonts that have glyph names; Windows Arial and Microsoft YaHei have none, and matplotlib's EPS output then showed no text at all in Ghostscript, so EPS on Windows embeds fonts as Type 3. Found by the Ghostscript test on the Windows CI machine (it stopped the first 0.3.1 build). A test draws the exported PDF/EPS with Ghostscript when available (CI: Windows).
- Windows in-app update: Setup writes a log (`%TEMP%\galvaplot_setup.log`); the CI update drill waits for the app process only.

## 0.3.0 (2026-11-22)

- In-app update: "立即更新" in the update dialog downloads the new package, checks it against the SHA-256 digest GitHub publishes for the release asset, then replaces the installed copy and reopens it. Updates installed this way carry no "downloaded from the internet" mark, so macOS / Windows do not ask for approval again (only the first install does). macOS: copies in a writable folder (also when macOS runs the app translocated); Windows: copies installed with the Setup program (silent update, `/RELAUNCH=1` reopens the app). The portable zip and source checkouts keep the download link.
- Fix: "更多设置" in the preview's right-click menu did nothing (it built the settings panel instead of opening the dialog); GUI regression test added.
- CI: after packaging, an installed copy updates itself to the newest published release on Windows and macOS (non-blocking check).

## 0.2.1 (2026-11-18)

- macOS disk image: the window now has a background with a drag-to-Applications arrow and the first-launch steps (press "Done", not "Move to Trash"; then System Settings → Privacy & Security → Open Anyway). The layout comes from a template image (`assets/dmg/template.dmg`, made once with Finder by `tools/make_dmg_template.sh`), so CI needs no Finder scripting; CI checks the layout files are in the image.
- README: the same steps with a picture.

## 0.2.0 (2026-11-18)

- New arrangement "所有圈+所有电池" for voltage profiles and dQ/dV: every selected cycle of every cell in one panel (colour = cell, line style = cycle; shades of the cell colour when there are more than 4 cycles).
- Right-click menu on the preview: copy one sub-plot's data as tab-separated text (pastes into Excel / Origin), copy or save one sub-plot on its own, show only / hide a sub-plot, plus the whole-figure actions.
- Neware `.ndax`: the active-material mass set in BTS (`Step.xml` → `Head_Info/SCQ`, in µg) is read and fills the "质量 mg" column unless the user typed a value; the file table's right-click menu can restore it.
- "检查更新" (check for updates) in the status bar: asks the GitHub Releases API for the latest version; automatic check at most once a day at start-up, can be switched off; nothing is downloaded or installed automatically.
- Invalid input in the mass column keeps the previous value instead of clearing it.

## 0.1.0 (2026-11-17)

First public version.

- Reads LAND `.cex` and Neware `.ndax` (BTS 8.x, ndc v17) raw files (reverse-engineered readers) and, experimentally, Excel/CSV/TXT exports.
- Four figure types: voltage profiles, cycling metrics, voltage–time, dQ/dV.
- Up to 10 files; editable curve names with `_{}` / `^{}` shortcuts; per-curve colour and line style.
- Capacity in mAh, mAh/g, mAh/cm² or % of a reference cycle; English or Chinese figure text.
- Footnote for test conditions; panel letters; copy to clipboard; PNG/SVG/PDF/TIFF; Excel data export; export-all.
- Last cycle that looks unfinished is left out of cycling plots by default (can be kept).
- Downloads: Windows installer (per-user, no admin rights), portable Windows zip, macOS disk image; CI installs each one and runs a self-test before publishing.
