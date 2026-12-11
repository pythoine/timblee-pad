# Building Timblee Pad 0.3.0

## Source run

```bash
python -m pip install -r timblee_pad/requirements.txt
python main.py --version
python main.py
```

Expected version output: `Timblee Pad 0.3.0`.

## Release checks

```bash
timblee_pad/qa/run-qa.sh
```

QA checks HTML/CSS/XML-family routing (including XSLT), absence of SVG document routing and automatic validation claims, Library sidebar drop-down/close behaviour, split editor-column Find placement, no-document Find/Edit state, Preview and the portable source-root contract.

No per-application AppImage or Windows packaging is supplied in this source tree.
