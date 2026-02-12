#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Kobo 平台命令处理
"""

from .api import Kobo, KoboException
from .settings import Settings

import colorama
import os


class Commands:
    def __init__(self, kobo: Kobo, settings: Settings):
        self.kobo = kobo
        self.settings = settings

    @staticmethod
    def __GetBookAuthor(book: dict) -> str:
        contributors = book.get("ContributorRoles")

        authors = []
        for contributor in contributors:
            role = contributor.get("Role")
            if role == "Author":
                authors.append(contributor["Name"])

        # Unfortunately the role field is not filled out in the data returned by the "library_sync" endpoint, so we only
        # use the first author and hope for the best. Otherwise we would get non-main authors too.
        if len(authors) == 0 and len(contributors) > 0:
            authors.append(contributors[0]["Name"])

        return " & ".join(authors)

    @staticmethod
    def __SanitizeFileName(fileName: str) -> str:
        result = ""
        for c in fileName:
            if c.isalnum() or " ,;.!(){}[]#$'-+@_".find(c) >= 0:
                result += c

        result = result.strip(" .")
        result = result[:100]  # Limit the length -- mostly because of Windows.
        return result

    @staticmethod
    def __MakeFileNameForBook(book: dict) -> str:
        fileName = ""

        author = Commands.__GetBookAuthor(book)
        if len(author) > 0:
            fileName = author + " - "

        fileName += book["Title"]
        fileName = Commands.__SanitizeFileName(fileName)
        fileName += ".epub"

        return fileName

    @staticmethod
    def __IsBookArchived(newEntitlement: dict) -> bool:
        bookEntitlement = newEntitlement.get("BookEntitlement")
        if bookEntitlement is None:
            return False

        isRemoved = bookEntitlement.get("IsRemoved")
        if isRemoved is None:
            return False

        return isRemoved

    def __GetBook(self, revisionId: str, outputPath: str) -> None:
        if os.path.isdir(outputPath):
            book = self.kobo.GetBookInfo(revisionId)
            fileName = Commands.__MakeFileNameForBook(book)
            outputPath = os.path.join(outputPath, fileName)
        else:
            parentPath = os.path.dirname(outputPath)
            if not os.path.isdir(parentPath):
                raise KoboException("The parent directory ('%s') of the output file must exist." % parentPath)

        print("Downloading book to '%s'." % outputPath)
        self.kobo.Download(revisionId, Kobo.DisplayProfile, outputPath)

    def __GetAllBooks(self, outputPath: str) -> None:
        if not os.path.isdir(outputPath):
            raise KoboException("The output path must be a directory when downloading all books.")

        bookList = self.kobo.GetMyBookList()

        for entitlement in bookList:
            newEntitlement = entitlement.get("NewEntitlement")
            if newEntitlement is None:
                continue

            bookMetadata = newEntitlement.get("BookMetadata")
            if bookMetadata is None:
                continue

            fileName = Commands.__MakeFileNameForBook(bookMetadata)
            outputFilePath = os.path.join(outputPath, fileName)

            # Skip archived books.
            if Commands.__IsBookArchived(newEntitlement):
                title = bookMetadata["Title"]
                author = Commands.__GetBookAuthor(bookMetadata)
                if len(author) > 0:
                    title += " by " + author

                print(colorama.Fore.LIGHTYELLOW_EX + ("Skipping archived book %s." % title) + colorama.Fore.RESET)
                continue

            print("Downloading book to '%s'." % outputFilePath)
            self.kobo.Download(bookMetadata["RevisionId"], Kobo.DisplayProfile, outputFilePath)

    def GetBookOrBooks(self, revisionId: str, outputPath: str, getAll: bool) -> None:
        revisionIdIsSet = (revisionId is not None) and len(revisionId) > 0

        if getAll:
            if revisionIdIsSet:
                raise KoboException("Got unexpected book identifier parameter ('%s')." % revisionId)

            self.__GetAllBooks(outputPath)
        else:
            if not revisionIdIsSet:
                raise KoboException("Missing book identifier parameter. Did you mean to use the --all parameter?")

            self.__GetBook(revisionId, outputPath)

    @staticmethod
    def __IsBookRead(newEntitlement: dict) -> bool:
        readingState = newEntitlement.get("ReadingState")
        if readingState is None:
            return False

        statusInfo = readingState.get("StatusInfo")
        if statusInfo is None:
            return False

        status = statusInfo.get("Status")
        return status == "Finished"

    def __GetBookList(self, listAll: bool) -> list:
        bookList = self.kobo.GetMyBookList()
        rows = []

        for entitlement in bookList:
            newEntitlement = entitlement.get("NewEntitlement")
            if newEntitlement is None:
                continue

            bookEntitlement = newEntitlement.get("BookEntitlement")
            if bookEntitlement is None:
                continue

            # Skip saved previews.
            if bookEntitlement.get("Accessibility") == "Preview":
                continue

            # Skip refunded books.
            if bookEntitlement.get("IsLocked"):
                continue

            if (not listAll) and Commands.__IsBookRead(newEntitlement):
                continue

            bookMetadata = newEntitlement["BookMetadata"]
            book = [bookMetadata["RevisionId"],
                    bookMetadata["Title"],
                    Commands.__GetBookAuthor(bookMetadata),
                    Commands.__IsBookArchived(newEntitlement)]
            rows.append(book)

        rows = sorted(rows, key=lambda columns: columns[1].lower())
        return rows

    def ListBooks(self, listAll: bool) -> None:
        rows = self.__GetBookList(listAll)
        for columns in rows:
            revisionId = colorama.Style.DIM + columns[0] + colorama.Style.RESET_ALL
            title = colorama.Style.BRIGHT + columns[1] + colorama.Style.RESET_ALL

            author = columns[2]
            if len(author) > 0:
                title += " by " + author

            archived = columns[3]
            if archived:
                title += colorama.Fore.LIGHTYELLOW_EX + " (archived)" + colorama.Fore.RESET

            print("%s \t %s" % (revisionId, title))

    @staticmethod
    def __ListBooksToPickFrom(rows: list) -> None:
        longestIndex = len("%d" % len(rows))

        for index, columns in enumerate(rows):
            alignedIndexText = str(index + 1).rjust(longestIndex, ' ')

            title = colorama.Style.BRIGHT + columns[1] + colorama.Style.RESET_ALL

            author = columns[2]
            if len(author) > 0:
                title += " by " + author

            archived = columns[3]
            if archived:
                title += colorama.Fore.LIGHTYELLOW_EX + " (archived)" + colorama.Fore.RESET

            print("%s. %s" % (alignedIndexText, title))

    @staticmethod
    def __GetPickedBookRows(rows: list) -> list:
        print("""\nEnter the number of the book(s) to download. Use comma or space to list multiple. Enter "all" to download all of them.""")
        indexText = input("Books: ")

        if indexText == "all":
            return rows

        indexList = indexText.replace(" ", ",").split(",")
        rowsToDownload = []

        for indexText in indexList:
            try:
                index = int(indexText.strip()) - 1
                if index >= 0 and index < len(rows):
                    rowsToDownload.append(rows[index])
            except Exception:
                pass

        return rowsToDownload

    def __DownloadPickedBooks(self, outputPath: str, rows: list) -> None:
        for columns in rows:
            revisionId = columns[0]
            title = columns[1]
            author = columns[2]
            archived = columns[3]

            if archived:
                if len(author) > 0:
                    title += " by " + author

                print(colorama.Fore.LIGHTYELLOW_EX + ("Skipping archived book %s." % title) + colorama.Fore.RESET)
            else:
                self.GetBookOrBooks(revisionId, outputPath, False)

    def PickBooks(self, outputPath: str, listAll: bool) -> None:
        rows = self.__GetBookList(listAll)
        Commands.__ListBooksToPickFrom(rows)
        rowsToDownload = Commands.__GetPickedBookRows(rows)
        self.__DownloadPickedBooks(outputPath, rowsToDownload)

    def ListWishListedBooks(self) -> None:
        rows = []

        wishList = self.kobo.GetMyWishList()
        for wishListEntry in wishList:
            productMetadata = wishListEntry.get("ProductMetadata")
            if productMetadata is None:
                continue

            book = productMetadata.get("Book")
            if book is None:
                continue

            title = colorama.Style.BRIGHT + book["Title"] + colorama.Style.RESET_ALL
            author = Commands.__GetBookAuthor(book)
            isbn = book.get("ISBN", "")

            row = title
            if len(author) > 0:
                row += " by " + author
            if len(isbn) > 0:
                row += " (ISBN: %s)" % isbn

            rows.append(row)

        rows = sorted(rows, key=lambda row: row.lower())
        print("\n".join(rows))

    def Info(self):
        print("The configuration file is located at:\n%s" % self.settings.SettingsFilePath)


# Command handlers for CLI integration
def handle_command(args):
    """处理 Kobo 平台的命令"""
    import logging
    
    colorama.init()
    
    # 检查是否有子命令
    if not hasattr(args, 'command') or not args.command:
        print("❌ 請指定命令")
        print("可用命令: login, list, download, pick, wishlist, info")
        return 1
    
    logger = logging.getLogger("kobo")
    if hasattr(args, 'verbose') and args.verbose:
        logger.setLevel(logging.DEBUG)
    
    settings = Settings()
    kobo = Kobo(settings, logger)
    commands = Commands(kobo, settings)
    
    # Initialize Kobo API for commands that need it
    if args.command != 'info':
        if not settings.AreAuthenticationSettingsSet():
            kobo.AuthenticateDevice()
        
        kobo.LoadInitializationSettings()
        
        if not settings.IsLoggedIn():
            kobo.Login()
    
    # Execute command
    try:
        if args.command == 'login':
            print("✅ Login successful!")
            return 0
        elif args.command == 'download':
            commands.GetBookOrBooks(args.book_id if hasattr(args, 'book_id') else None, 
                                   args.output_path, 
                                   args.all if hasattr(args, 'all') else False)
            return 0
        elif args.command == 'list':
            commands.ListBooks(args.all if hasattr(args, 'all') else False)
            return 0
        elif args.command == 'pick':
            commands.PickBooks(args.output_path, args.all if hasattr(args, 'all') else False)
            return 0
        elif args.command == 'wishlist':
            commands.ListWishListedBooks()
            return 0
        elif args.command == 'info':
            commands.Info()
            return 0
        else:
            print(f"❌ Unknown command: {args.command}")
            return 1
    except KoboException as e:
        logger.error(str(e))
        return 1
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1
