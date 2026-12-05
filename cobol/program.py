"""Process the book transaction described in ``src/INPUT.DAT``.

The files use fixed-width, sequential records, matching the layouts in
``src/program.cbl``. Run this script from any directory; paths are resolved
relative to this file just as the COBOL program's paths are relative to
``cobol/``.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INPUT = ROOT / "src" / "INPUT.DAT"

ACCOUNT_SIZE = 34  # X(4) + X(20) + 9(10)
BOOK_SIZE = 28  # X(4) + X(20) + X(4)
TRANSACTION_SIZE = 22  # X(4) + 9(10) + X(4) + X(4)
AMOUNT_SIZE = 10


def records(path: Path, size: int) -> list[bytes]:
    """Return fixed-width records, preserving every byte in each record."""
    contents = path.read_bytes()
    return [contents[offset : offset + size] for offset in range(0, len(contents), size)]


def main() -> None:
    input_record = INPUT.read_bytes()[:22].ljust(22, b" ")
    buyer_id = input_record[0:4]
    seller_id = input_record[4:8]
    book_id = input_record[8:12]

    accounts_path = DATA / "ACCOUNTS.DAT"
    books_path = DATA / "BOOKS.DAT"
    transactions_path = DATA / "TRANSACTIONS.DAT"
    account_rows = records(accounts_path, ACCOUNT_SIZE)
    book_rows = records(books_path, BOOK_SIZE)

    buyer_found = any(row[0:4] == buyer_id for row in account_rows)
    seller_found = any(row[0:4] == seller_id for row in account_rows)
    book_found = False
    valid_owner = False
    for row in book_rows:
        if row[0:4] == book_id:
            book_found = True
            if row[24:28] == seller_id:
                valid_owner = True

    if not (buyer_found and seller_found and book_found and valid_owner):
        print("Transaction failed due to validation errors")
        return

    # INPUT-AMOUNT is an unsigned, ten digit integer. WS-AMOUNT has two
    # implied decimal places, but its value is unchanged; assigning it back
    # to the integer account and transaction fields discards only fractions.
    amount_text = input_record[12:22]
    amount = int(amount_text)
    updated_accounts = []
    for row in account_rows:
        account_id = row[0:4]
        balance = int(row[24:34]) if row[24:34].isdigit() else 0
        if account_id == buyer_id:
            balance -= amount
        if account_id == seller_id:
            balance += amount
        updated_accounts.append(row[:24] + f"{balance:010d}".encode("ascii"))
    accounts_path.write_bytes(b"".join(updated_accounts))

    updated_books = []
    for row in book_rows:
        if row[0:4] == book_id:
            row = row[:24] + buyer_id
        updated_books.append(row)
    books_path.write_bytes(b"".join(updated_books))

    transaction = book_id + f"{amount:010d}".encode("ascii") + seller_id + buyer_id
    with transactions_path.open("ab") as output:
        output.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
