"""Users: creation and login checks. Used by the API and by the terminal commands."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.errors import AuthenticationError, DomainError, ValidationError
from app.core.models.enums import RoleType
from app.core.models.id_models import UserId
from app.core.observability import observed
from app.core.security import PasswordHasher
from app.modules.users.controllers.models.requests import MAX_PASSWORD_LENGTH, MIN_PASSWORD_LENGTH
from app.modules.users.repositories.models.tables import User
from app.modules.users.repositories.user_repository import UserRepository


class UserService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], passwords: PasswordHasher) -> None:
        self._session_factory = session_factory
        self._passwords = passwords

    @observed(name="users.create", fields=["email", "role"], level="info")
    async def create(self, email: str, password: str, role: RoleType) -> User:
        """Creates an active user; the email is stored trimmed and lowercase, the password as an argon2 hash.

        Raises:
            ValidationError: Email without "@", or password shorter or longer than allowed.
            DomainError: Another user already has this email (code "email_taken").
        """
        email = _normalize(email)
        _check_new_credentials(email, password)
        email_taken = DomainError("A user with this email already exists", code="email_taken")
        try:
            async with self._session_factory.begin() as session:
                users = UserRepository(session)
                if await users.is_email_taken(email):
                    raise email_taken
                user = User(email=email, password_hash=self._passwords.hash(password), role=role)
                users.add(user)
        except IntegrityError as exc:
            # Two creations with the same email at the same time: the unique constraint stops the second one.
            raise email_taken from exc
        return user

    @observed(name="users.authenticate", fields=["email"], level="info")
    async def authenticate(self, email: str, password: str) -> User:
        """Returns the user if email and password match an active account.

        Raises:
            AuthenticationError: Unknown email, wrong password or disabled account; the same error for all three,
                so the response does not tell which emails exist.
        """
        async with self._session_factory() as session:
            user = await UserRepository(session).find_by_email(_normalize(email))
        if user is None or not self._passwords.verify(password, user.password_hash) or not user.is_active:
            raise AuthenticationError("Wrong email or password", code="wrong_credentials")
        return user

    async def get_active(self, user_id: UserId) -> User:
        """Returns the user of a valid token.

        Raises:
            AuthenticationError: The user no longer exists or was disabled after the login.
        """
        async with self._session_factory() as session:
            user = await UserRepository(session).get(user_id)
        if user is None or not user.is_active:
            raise AuthenticationError("User not found or disabled", code="user_disabled")
        return user


def _check_new_credentials(email: str, password: str) -> None:
    if "@" not in email:
        raise ValidationError("Email is not valid", code="invalid_email")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters", code="password_too_short")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValidationError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters", code="password_too_long")


def _normalize(email: str) -> str:
    return email.strip().lower()
