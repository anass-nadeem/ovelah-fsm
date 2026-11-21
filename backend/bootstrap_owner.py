"""Run interactively on an explicitly selected database to provision its first named owner."""
import argparse
from getpass import getpass

from pydantic import BaseModel, EmailStr, Field
from app.accounts import first_owner


class Details(BaseModel):
    name: str = Field(min_length=1,max_length=160)
    email: EmailStr
    password: str = Field(min_length=15,max_length=256)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--company",required=True)
    args = parser.parse_args()
    name = input("Verified owner's full name: ").strip()
    email = input("Verified owner's email: ").strip()
    password = getpass("New owner password (at least 15 characters): ")
    if password != getpass("Repeat password: "):
        parser.exit(1,"Passwords differ.\n")
    try:
        details = Details(name=name,email=email,password=password)
    except ValueError:
        parser.exit(1,"Invalid name, email or password length.\n")
    first_owner(args.company.strip().upper(), details.name, str(details.email), details.password)
    print("Named owner created.")
