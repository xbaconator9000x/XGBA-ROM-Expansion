# Stock FireRed 1.0 binary phonebox candidate
Source only; requires exact separately supplied donor and approved art. No ROM or art is distributed in this checkpoint.
- Donor 16 MiB SHA256 3d0c79f1627022e18765766f6cb5ea067f6b5bf7dca115552189ad65a5c3a8ac
- Approved orange 32x48 PNG SHA256 867036bd7e2564d8e412ab6283a0761f9e9efb3c95233d789f6fbd2be9732612
- Candidate SHA256 9c1fb82a8dd6fde8e1dbdd38833d851f43d33cc4332c4d7a5ba7c083cf491ad3, same length, 4167 differing bytes.
- Native Pallet map (3,0), tile (20,13), south-facing event local ID4, new graphics ID152 and native menu65 with six other worlds plus Cancel.
- Original event arrays, graphics table and native menu/palette rows preserved in cloned tables. Existing original palette zero row retained and explicit sentinel 0x11ff appended after new tag. Original known table references alone repointed; graphics bounds expands 151 to152. Tail 0xff0000 onward verified fully erased; build verifies all other bytes restored to exact donor.
- Native request is existing authenticated guest MMIO protocol with stock special vars 0x020370b8/0x020370d0. This executable emitter is independently compared with prior FR source-built and EE request pins.
- Candidate is not approved for travel registry until native field rendering, menu, authenticated guest request and arrival/return/saved state verified. Stock native ABI must be separately pinned; do not reuse source-built FR addresses without proof.
- Source-only command: python tools/xgba_tardis_stock_fr_installer.py DONOR APPROVED_PNG PRIVATE_NEW_OUTPUT
- Tests: python -m unittest discover -s tests -p test_xgba_tardis_stock_fr_installer.py with optional XGBA_STOCK_FR and XGBA_APPROVED_ORANGE paths for exact private candidate test.
