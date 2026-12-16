# Render checklist

## Before rendering plates
- [ ] Shot list and keyword sheet approved by the owner (names and date recorded)
- [ ] One test frame per world viewed (640 px, 8 samples)
- [ ] Faces: irises visible, gaze aimed; hands whole and inside frame; hair not through clothes
- [ ] Originals backed up (`_vN/`), new project folder only
- [ ] Time estimate in IST sent

## Before building the edit
- [ ] `keyword_lock` comparison IDENTICAL against the locked sheet
- [ ] Transition midpoints checked (no doubled subject, no face > 40 % of frame width, no text over a face)
- [ ] Narration md5 equals the lock

## Before sending a preview
- [ ] `render_qc.py` PASS (format, md5, sync offset 0, -14 LUFS / -1 dBTP, black only where planned, no freeze, decode)
- [ ] Contact sheet + pop scan + face/hand crops reviewed
- [ ] Every owner note from the last round checked at its timestamp
- [ ] Known limits written in the message
- [ ] NO final export started

## Final export (only after "approved")
- [ ] Reuse the approved frames bit-for-bit if already master quality (H.264 CRF 16, 1080x1920, 30 fps)
- [ ] AAC 320 kbps 48 kHz, faststart
- [ ] `render_qc.py` PASS again; picture stream identical to the approved preview
- [ ] Revision log updated with the approval
