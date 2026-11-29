
from app.extensions import db


class UserPermission(db.Model):
    __tablename__ = "user_permissions"

    user_permission_id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    permission_id = db.Column(
        db.Integer,
        db.ForeignKey("permissions.permission_id"),
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "permission_id",
            name="unique_user_permission"
        ),
    )

    user = db.relationship(
        "User",
        backref=db.backref(
            "permission_assignments",
            lazy="dynamic",
            cascade="all, delete-orphan"
        )
    )

    permission = db.relationship(
        "Permission",
        backref=db.backref(
            "user_assignments",
            lazy="dynamic"
        )
    )

    def __repr__(self):
        return (
            f"<UserPermission "
            f"user_id={self.user_id} "
            f"permission_id={self.permission_id}>"
        )
