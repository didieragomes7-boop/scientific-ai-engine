import sqlite3

from contextlib import closing

from knowledge.source_bundle import (
    SourceBundle,
    compile_bundle
)

from knowledge.storage import KnowledgeStorage

from knowledge.retrieval import MAX_CORPUS_DOCUMENTS


IMPORT_METHOD = "atomic_source_bundle_v1"


class KnowledgeImporter:

    def __init__(self, storage):

        if type(storage) is not KnowledgeStorage:

            raise TypeError(
                "KnowledgeStorage required"
            )

        self.storage = storage

    def import_bundle(self, bundle):

        if type(bundle) is not SourceBundle:

            raise TypeError(
                "Compiled SourceBundle required"
            )

        # Validate the complete collection before
        # opening the destination database.

        bundle = compile_bundle(
            bundle.to_dict()
        )

        fingerprint = bundle.fingerprint()

        receipts = []

        with closing(
            sqlite3.connect(
                self.storage.db_path,
                timeout=10
            )
        ) as conn:

            with conn:

                conn.execute("BEGIN IMMEDIATE")

                self.storage.check_schema(
                    conn,
                    initialize=True
                )

                for document in bundle.documents:

                    receipt = (
                        self.storage._save_in_transaction(
                            conn,
                            document
                        )
                    )

                    receipts.append(receipt)

                document_count = conn.execute(
                    """
                    SELECT COUNT(*)
                    FROM knowledge_documents
                    """
                ).fetchone()[0]

                if document_count > MAX_CORPUS_DOCUMENTS:

                    raise ValueError(
                        "Import would exceed searchable corpus capacity"
                    )

                # Verify every imported document before
                # committing the complete transaction.

                for document in bundle.documents:

                    row = self.storage.select_document(
                        conn,
                        document.document_id
                    )

                    if row is None:

                        raise ValueError(
                            "Imported document missing"
                        )

                    restored = (
                        self.storage.decode_document(row)
                    )

                    if restored != document:

                        raise ValueError(
                            "Imported document verification failed"
                        )

        # Reaching this point requires a successful commit.

        stored_count = sum(
            receipt["status"] == "stored"
            for receipt in receipts
        )

        existing_count = sum(
            receipt["status"] == "already_stored"
            for receipt in receipts
        )

        return {
            "schema_version": 1,
            "status": (
                "imported"
                if stored_count
                else "already_imported"
            ),
            "import_method": IMPORT_METHOD,
            "collection_id": bundle.collection_id,
            "bundle_sha256": fingerprint,
            "provenance_method": bundle.provenance_method,
            "bundle_document_count": len(
                bundle.documents
            ),
            "stored_count": stored_count,
            "existing_count": existing_count,
            "corpus_document_count": document_count,
            "source_policy_passed": True,
            "source_authenticity_verified_by_engine": False,
            "network_accessed_by_engine": False,
            "transaction_committed": True,
            "documents": receipts
        }
