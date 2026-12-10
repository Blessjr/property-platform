"""Health checks + backups + error + security monitoring."""

from __future__ import annotations

import os
import shutil
import sqlite3
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import connection
from django.utils import timezone

from .models import Backup, ErrorLog, FailedLogin


# ------------------------------- system health -------------------------------
def check_database():
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return {"ok": True, "error": ""}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300]}


def check_migrations():
    try:
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command("showmigrations", "--plan", stdout=out)
        lines = [l for l in out.getvalue().splitlines() if l.strip()]
        pending = [l for l in lines if "[ ]" in l]
        return {"ok": not pending, "pending": len(pending)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300]}


def check_static():
    ok = Path(settings.BASE_DIR / "static").exists()
    return {"ok": ok}


def check_disk():
    try:
        total, used, free = shutil.disk_usage(settings.BASE_DIR)
        return {"ok": free > 50 * 1024 * 1024, "free_bytes": free, "total_bytes": total, "used_bytes": used}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300]}


def system_health():
    db = check_database()
    migrations = check_migrations()
    disk = check_disk()
    errors_24h = ErrorLog.objects.filter(created_at__gte=timezone.now() - timedelta(hours=24)).count()
    failed_logins_24h = FailedLogin.objects.filter(created_at__gte=timezone.now() - timedelta(hours=24)).count()
    last_backup = Backup.objects.filter(status=Backup.Status.OK).order_by("-created_at").first()
    healthy = db["ok"] and migrations.get("ok", True)
    return {
        "ok": healthy,
        "database": db,
        "migrations": migrations,
        "static": check_static(),
        "disk": disk,
        "errors_24h": errors_24h,
        "failed_logins_24h": failed_logins_24h,
        "last_backup": last_backup,
        "timezone": settings.TIME_ZONE,
        "debug": settings.DEBUG,
    }


# ------------------------------- error logging -------------------------------
def record_error(message, source="", level="ERROR", path="", traceback=""):
    return ErrorLog.objects.create(message=message[:5000], source=source[:200], level=level, path=path[:500], traceback=traceback[:10000])


def record_failed_login(username="", ip_address=None, user_agent="", reason=""):
    return FailedLogin.objects.create(
        username=username[:150], ip_address=ip_address or None, user_agent=(user_agent or "")[:300], reason=reason[:200]
    )


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


# ------------------------------- backups -------------------------------
def backup_dir() -> Path:
    d = Path(os.environ.get("BACKUP_DIR", settings.BASE_DIR / "backups"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def backup_database(dest=None, note="manual"):
    """Create a SQLite DB dump backup (or copy file backup) + `Backup` row. Returns `Backup`."""
    db_conf = settings.DATABASES["default"]
    src = db_conf.get("NAME", "")
    engine = db_conf.get("ENGINE", "")
    stamp = timezone.now().strftime("%Y%m%d_%H%M%S")
    dest_path = Path(dest) if dest else backup_dir() / f"backup_{stamp}.sqlite3"
    try:
        if "sqlite" in engine and src:
            src_str = str(src)
            in_memory = src_str == ":memory:" or src_str.startswith("file:memory") or src_str.startswith("file::memory")
            src_conn = sqlite3.connect(src_str, uri=src_str.startswith("file:"))
            dest_conn = sqlite3.connect(str(dest_path))
            if in_memory or Path(src_str).exists():
                src_conn.backup(dest_conn)
            dest_conn.close()
            src_conn.close()
        elif src and Path(str(src)).exists():
            shutil.copyfile(str(src), str(dest_path))

        size = dest_path.stat().st_size if dest_path.exists() else 0
        backup = Backup.objects.create(name=dest_path.name, path=str(dest_path), size_bytes=size, kind="sqlite", status=Backup.Status.OK, note=note)
    except Exception as exc:  # noqa: BLE001
        backup = Backup.objects.create(name=dest_path.name, path=str(dest_path), status=Backup.Status.FAILED, note=f"{note}: {exc}"[:500])
    return backup


def list_backups(limit=50):
    return list(Backup.objects.order_by("-created_at")[:limit])


def restore_backup(backup_path):
    """Restore SQLite DB from a backup file. Creates a safety backup first. Returns `Backup`."""
    src = Path(backup_path)
    if not src.exists():
        raise FileNotFoundError(str(src))
    safety = backup_database(note="pre-restore safety backup")
    db_conf = settings.DATABASES["default"]
    dest = db_conf.get("NAME", "")
    if "sqlite" in db_conf.get("ENGINE", "") and dest:
        shutil.copyfile(str(src), str(dest))
    return safety


def cleanup_retention(days=30):
    """Remove backups + error logs older than `days`. Returns removed counts."""
    cutoff = timezone.now() - timedelta(days=days)
    removed = 0
    for backup in Backup.objects.filter(created_at__lt=cutoff):
        try:
            p = Path(backup.path)
            if p.exists():
                p.unlink()
        except OSError:
            pass
        backup.delete()
        removed += 1
    errors = ErrorLog.objects.filter(created_at__lt=cutoff).delete()[0]
    failed = FailedLogin.objects.filter(created_at__lt=cutoff).delete()[0]
    return {"backups_removed": removed, "errors_removed": errors, "failed_logins_removed": failed}
