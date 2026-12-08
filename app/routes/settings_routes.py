import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    render_template,
    abort,
    request,
    current_app,
    flash,
    redirect,
    url_for,
    send_file,
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from app.extensions import db


settings_bp = Blueprint(
    "settings",
    __name__,
    url_prefix="/settings"
)


def admin_required():
    if not current_user.is_admin():
        abort(403)


def get_database_config():
    """Get MySQL connection details from the active SQLAlchemy engine."""
    url = db.engine.url

    return {
        "host": url.host or "127.0.0.1",
        "port": str(url.port or 3306),
        "username": url.username or "",
        "password": url.password or "",
        "database": url.database or "",
    }


def get_mysql_command(tool_name):
    """Find MySQL executable."""
    executable = shutil.which(tool_name)

    if not executable and os.name == "nt":
        executable = shutil.which(f"{tool_name}.exe")

    if not executable and os.name == "nt":
        mysql_bin = Path(
            r"C:\Program Files\MySQL\MySQL Server 8.0\bin"
        )

        executable = mysql_bin / f"{tool_name}.exe"

        if not executable.exists():
            executable = None

    if not executable:
        raise FileNotFoundError(
            f"{tool_name} was not found. Please check MySQL installation."
        )

    return str(executable)


def get_backup_folder():
    folder = Path(current_app.instance_path) / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def run_database_backup():
    """Create a MySQL database backup and return its file path."""
    config = get_database_config()
    mysqldump = get_mysql_command("mysqldump")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{config['database']}_backup_{timestamp}.sql"
    backup_path = get_backup_folder() / filename

    command = [
        mysqldump,
        "--host", config["host"],
        "--port", config["port"],
        "--user", config["username"],
        "--default-character-set=utf8mb4",
        "--single-transaction",
        "--routines",
        "--triggers",
        "--events",
        config["database"],
    ]

    env = os.environ.copy()
    env["MYSQL_PWD"] = config["password"]

    try:
        with open(backup_path, "wb") as backup_file:
            result = subprocess.run(
                command,
                stdout=backup_file,
                stderr=subprocess.PIPE,
                env=env,
                timeout=300,
                check=False,
            )

        if result.returncode != 0:
            backup_path.unlink(missing_ok=True)
            error = result.stderr.decode("utf-8", errors="replace")
            raise RuntimeError(error or "MySQL backup failed.")

        if backup_path.stat().st_size == 0:
            backup_path.unlink(missing_ok=True)
            raise RuntimeError("The generated backup file is empty.")

        return backup_path

    except Exception:
        backup_path.unlink(missing_ok=True)
        raise


def get_backup_history():
    """Return available SQL backup files, newest first."""
    folder = get_backup_folder()
    backups = []

    for path in sorted(
        folder.glob("*.sql"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    ):
        backups.append({
            "filename": path.name,
            "created_at": datetime.fromtimestamp(
                path.stat().st_mtime
            ),
            "size": path.stat().st_size,
            "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        })

    return backups


# System Settings Dashboard
@settings_bp.route("/")
@login_required
def index():
    admin_required()
    return render_template("settings/index.html")


# Date & Time Settings
@settings_bp.route("/date-time")
@login_required
def date_time():
    admin_required()
    return render_template("settings/date_time.html")


# Backup & Restore
@settings_bp.route("/backup", methods=["GET", "POST"])
@login_required
def backup():
    admin_required()

    if request.method == "POST":
        action = request.form.get("action")

        # Create and download a database backup
        if action == "create_backup":
            try:
                backup_path = run_database_backup()

                return send_file(
                    backup_path,
                    as_attachment=True,
                    download_name=backup_path.name,
                    mimetype="application/sql",
                )

            except Exception as error:
                current_app.logger.exception("Database backup failed.")
                flash(
                    f"Backup failed: {error}",
                    "danger"
                )

        # Restore a selected SQL backup
        elif action == "restore_backup":
            uploaded_file = request.files.get("backup_file")

            if not uploaded_file or not uploaded_file.filename:
                flash("Please select a backup file.", "warning")
                return redirect(url_for("settings.backup"))

            filename = secure_filename(uploaded_file.filename)

            if not filename.lower().endswith(".sql"):
                flash("Only .sql backup files are supported.", "danger")
                return redirect(url_for("settings.backup"))

            backup_folder = get_backup_folder()
            temporary_path = None

            try:
                # Save the uploaded SQL file temporarily
                temporary_path = backup_folder / f"restore_{filename}"
                uploaded_file.save(temporary_path)

                if temporary_path.stat().st_size == 0:
                    raise ValueError("The selected backup file is empty.")

                # Create a safety backup before restoring
                run_database_backup()

                config = get_database_config()
                mysql = get_mysql_command("mysql")

                command = [
                    mysql,
                    "--host", config["host"],
                    "--port", config["port"],
                    "--user", config["username"],
                    "--default-character-set=utf8mb4",
                    config["database"],
                ]

                env = os.environ.copy()
                env["MYSQL_PWD"] = config["password"]

                with open(temporary_path, "rb") as sql_file:
                    result = subprocess.run(
                        command,
                        stdin=sql_file,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        env=env,
                        timeout=600,
                        check=False,
                    )

                if result.returncode != 0:
                    error = result.stderr.decode(
                        "utf-8",
                        errors="replace"
                    )
                    raise RuntimeError(error or "Database restore failed.")

                flash(
                    "Database restored successfully. Please check your records.",
                    "success"
                )

            except Exception as error:
                current_app.logger.exception("Database restore failed.")
                flash(f"Restore failed: {error}", "danger")

            finally:
                if temporary_path and temporary_path.exists():
                    temporary_path.unlink()

        else:
            flash("Invalid backup action.", "warning")

        return redirect(url_for("settings.backup"))

    backups = get_backup_history()

    last_backup = backups[0] if backups else None

    return render_template(
        "settings/backup.html",
        backups=backups,
        last_backup=last_backup,
    )


# About System
@settings_bp.route("/about")
@login_required
def about():
    admin_required()
    return render_template("settings/about.html")