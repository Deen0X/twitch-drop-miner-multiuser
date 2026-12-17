#!/usr/bin/env python3
"""Gestiona incidencias reportadas por usuarios desde Telegram.

Uso:
  python tools/reports.py list
  python tools/reports.py show <id|prefijo>
  python tools/reports.py resolve <id|prefijo> ["nota de resolución"]
  python tools/reports.py drafts

Los datos viven en data/reports/ (ignorado por git). Este script solo usa
stdlib y no depende del servidor: puede ejecutarse con las incidencias ya
sincronizadas desde producción (ver tools/pull-reports.ps1).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "data" / "reports"
PENDING = REPORTS / "pending"
RESOLVED = REPORTS / "resolved"
IMAGES = REPORTS / "images"
DRAFTS = REPORTS / "drafts.json"


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _find(token: str, folder: Path) -> Path | None:
    if not folder.exists():
        return None
    exact = folder / f"{token}.json"
    if exact.exists():
        return exact
    matches = sorted(folder.glob(f"{token}*.json"))
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        print(f"Ambiguo: {', '.join(p.stem for p in matches)}", file=sys.stderr)
    return None


def cmd_list(args) -> None:
    files = sorted(PENDING.glob("*.json")) if PENDING.exists() else []
    if not files:
        print("No hay incidencias pendientes.")
        return
    print(f"Incidencias pendientes: {len(files)}\n")
    for path in files:
        d = _load(path)
        who = d.get("display_name") or d.get("username") or f"user {d.get('user_id')}"
        text = " ".join((d.get("text") or "").split())
        preview = text[:70] + ("..." if len(text) > 70 else "")
        print(f"  {d.get('id', path.stem):<28} | {who:<18} | {d.get('created_at', '?')} "
              f"| {len(d.get('photos') or [])} img | {preview or '(sin texto)'}")


def cmd_show(args) -> None:
    path = _find(args.id, PENDING) or _find(args.id, RESOLVED)
    if path is None:
        print(f"No se encontró la incidencia '{args.id}'.", file=sys.stderr)
        sys.exit(1)
    d = _load(path)
    print(f"=== {d.get('id', path.stem)} [{d.get('status', '?')}] ===")
    print(f"Usuario : {d.get('display_name') or d.get('username')} "
          f"(id={d.get('user_id')}, chat={d.get('chat_id')})")
    print(f"Fecha   : {d.get('created_at', '?')}")
    print("Texto   :")
    print("  " + (d.get("text") or "(sin texto)").replace("\n", "\n  "))
    photos = d.get("photos") or []
    print(f"Capturas ({len(photos)}):")
    for name in photos:
        p = IMAGES / name
        mark = "OK" if p.exists() else "FALTA"
        print(f"  [{mark}] {p}")
    if d.get("status") == "resolved":
        print(f"Resolución ({d.get('resolved_at', '?')}): {d.get('resolution') or '-'}")


def cmd_resolve(args) -> None:
    path = _find(args.id, PENDING)
    if path is None:
        print(f"No se encontró una incidencia pendiente '{args.id}'.", file=sys.stderr)
        sys.exit(1)
    d = _load(path)
    d["status"] = "resolved"
    from datetime import datetime, timezone
    d["resolved_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    d["resolution"] = args.note or ""
    RESOLVED.mkdir(parents=True, exist_ok=True)
    target = RESOLVED / path.name
    target.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    path.unlink()
    print(f"Incidencia {d.get('id')} marcada como resuelta.")


def cmd_drafts(args) -> None:
    drafts = _load(DRAFTS) if DRAFTS.exists() else {}
    if not drafts:
        print("No hay borradores en curso.")
        return
    print(f"Borradores: {len(drafts)}")
    for key, d in drafts.items():
        text = " ".join(" ".join(d.get("text") or []).split())
        print(f"  user {key}: {len(d.get('photos') or [])} img | "
              f"{text[:60] or '(sin texto)'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="listar incidencias pendientes").set_defaults(fn=cmd_list)
    p_show = sub.add_parser("show", help="ver detalle de una incidencia")
    p_show.add_argument("id")
    p_show.set_defaults(fn=cmd_show)
    p_res = sub.add_parser("resolve", help="marcar incidencia como resuelta")
    p_res.add_argument("id")
    p_res.add_argument("note", nargs="?", default="")
    p_res.set_defaults(fn=cmd_resolve)
    sub.add_parser("drafts", help="ver borradores en curso").set_defaults(fn=cmd_drafts)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
