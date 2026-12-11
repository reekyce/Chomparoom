import json
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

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
from app.models import UserPreference


settings_bp = Blueprint(
    "settings",
    __name__,
    url_prefix="/settings"
)


def admin_required():
    if not current_user.is_admin():
        abort(403)

def get_system_settings():
    settings_file = Path(current_app.instance_path) / "system_settings.json"

    defaults = {
        "timezone": "Asia/Phnom_Penh",
        "date_format": "DD/MM/YYYY",
        "time_format": "24",
        "first_day_of_week": "monday",
    }

    if not settings_file.exists():
        return defaults

    try:
        with open(settings_file, "r", encoding="utf-8") as file:
            saved_settings = json.load(file)

        if not isinstance(saved_settings, dict):
            return defaults

        return {**defaults, **saved_settings}

    except (OSError, json.JSONDecodeError):
        current_app.logger.exception("Could not read system settings.")
        return defaults


def get_datetime_preview(settings):
    timezone = ZoneInfo(settings["timezone"])
    now = datetime.now(timezone)

    date_formats = {
        "DD/MM/YYYY": "%d/%m/%Y",
        "MM/DD/YYYY": "%m/%d/%Y",
        "YYYY-MM-DD": "%Y-%m-%d",
    }

    date_format = date_formats.get(
        settings["date_format"],
        "%d/%m/%Y"
    )

    if settings["time_format"] == "12":
        time_format = "%I:%M:%S %p"
    else:
        time_format = "%H:%M:%S"

    return {
        "date": now.strftime(date_format),
        "time": now.strftime(time_format),
        "timezone": settings["timezone"],
    }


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
@settings_bp.route("/date-time", methods=["GET", "POST"])
@login_required
def date_time():
    admin_required()

    settings = get_system_settings()

    if request.method == "POST":

        # Keep existing values when a field is not submitted.
        timezone_name = request.form.get(
            "timezone", settings["timezone"]
        ).strip()

        date_format = request.form.get(
            "date_format", settings["date_format"]
        ).strip()

        time_format = request.form.get(
            "time_format", settings["time_format"]
        ).strip()

        first_day = request.form.get(
            "first_day_of_week", settings["first_day_of_week"]
        ).strip()

        # Build updated settings while preserving unchanged values.
        new_settings = {
            "timezone": timezone_name,
            "date_format": date_format,
            "time_format": time_format,
            "first_day_of_week": first_day,
        }

        allowed_date_formats = [
            "DD/MM/YYYY",
            "MM/DD/YYYY",
            "YYYY-MM-DD",
        ]

        allowed_time_formats = ["12", "24"]

        allowed_first_days = ["monday", "sunday"]

        temporary_file = None

        try:
            # Validate timezone.
            ZoneInfo(timezone_name)

            # Validate date format.
            if date_format not in allowed_date_formats:
                raise ValueError("Invalid date format.")

            # Validate time format.
            if time_format not in allowed_time_formats:
                raise ValueError("Invalid time format.")

            # Validate first day of week.
            if first_day not in allowed_first_days:
                raise ValueError("Invalid first day of week.")

            # Save settings.
            settings_file = (
                Path(current_app.instance_path)
                / "system_settings.json"
            )

            temporary_file = settings_file.with_suffix(".tmp")

            with open(
                temporary_file,
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    new_settings,
                    file,
                    indent=4
                )

            # Replace the original file after closing the temporary file.
            temporary_file.replace(settings_file)

            flash(
                "Date & Time settings saved successfully.",
                "success"
            )

            return redirect(url_for("settings.date_time"))

        except (ZoneInfoNotFoundError, ValueError) as error:
            flash(str(error), "danger")

        except OSError:
            current_app.logger.exception(
                "Could not save system settings."
            )

            flash(
                "Could not save Date & Time settings. Please try again.",
                "danger"
            )

        finally:
            # Clean up temporary file if saving fails.
            if temporary_file and temporary_file.exists():
                temporary_file.unlink()

        settings = get_system_settings()

    return render_template(
        "settings/date_time.html",
        settings=settings,
        preview=get_datetime_preview(settings)
    )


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


# appearance
@settings_bp.route("/appearance", methods=["GET", "POST"])
@login_required
def appearance():
    preference = UserPreference.query.filter_by(
        user_id=current_user.user_id
    ).first()

    # Create default preference if not found
    if preference is None:
        preference = UserPreference(
            user_id=current_user.user_id,
            font_size="medium"
        )
        db.session.add(preference)
        db.session.commit()

    if request.method == "POST":

        font_size = request.form.get("font_size", "medium").lower()

        allowed_sizes = ["small", "medium", "large"]

        if font_size not in allowed_sizes:
            flash("Invalid text size selected.", "danger")
            return redirect(url_for("settings.appearance"))

        preference.font_size = font_size

        db.session.commit()

        flash("Text size updated successfully.", "success")

        return redirect(url_for("settings.appearance"))

    return render_template(
        "settings/appearance.html",
        preference=preference
    )