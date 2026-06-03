from dataclasses import dataclass

from app.core.security import create_access_token, hash_password, verify_password
from app.modules.users.models import User
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import LoginResponse, RegisterRequest, UserResponse


@dataclass
class AuthError(Exception):
    status_code: int
    message: str


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def register(self, request: RegisterRequest) -> User:
        existing_user = await self.repository.get_by_email(request.email)

        if existing_user is not None:
            raise AuthError(status_code=409, message="Email is already registered")

        user = User(
            email=request.email.lower(),
            full_name=request.full_name.strip(),
            password_hash=hash_password(request.password),
            role="customer",
            is_active=True,
        )

        return await self.repository.add_user(user)

    async def login(self, email: str, password: str) -> LoginResponse:
        user = await self.repository.get_by_email(email)

        if (
            user is None
            or not user.is_active
            or user.password_hash is None
            or not verify_password(password, user.password_hash)
        ):
            raise AuthError(status_code=401, message="Invalid email or password")

        return LoginResponse(
            access_token=create_access_token(user.id),
            user=UserResponse.model_validate(user),
        )
