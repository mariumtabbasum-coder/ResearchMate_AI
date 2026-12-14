from pinecone import Pinecone, ServerlessSpec


class VectorService:
    DIMENSION = 3072
    FALLBACK_NAMESPACE = "researchmate-ai"

    def __init__(self, config):
        self.config = config
        self.pc = None
        self.index = None
        self.error = None
        self.index_name = None
        self.namespace = None

        api_key = config.get("PINECONE_API_KEY")
        if not api_key:
            self.error = "PINECONE_API_KEY is not configured."
            return

        try:
            self.pc = Pinecone(api_key=api_key)
            configured_name = config["PINECONE_INDEX_NAME"]
            listed = self.pc.list_indexes()
            existing = [item["name"] if isinstance(item, dict) else item.name for item in listed]

            if configured_name in existing:
                self.index_name = configured_name
            else:
                # An existing dimension-compatible index avoids consuming another
                # project index slot. Keep this app's vectors isolated in a namespace.
                self.index_name = self._find_compatible_index(existing)
                if self.index_name:
                    self.namespace = self.FALLBACK_NAMESPACE
                else:
                    self.pc.create_index(
                        name=configured_name,
                        dimension=self.DIMENSION,
                        metric="cosine",
                        spec=ServerlessSpec(
                            cloud=config["PINECONE_CLOUD"],
                            region=config["PINECONE_REGION"],
                        ),
                    )
                    self.index_name = configured_name

            self.index = self.pc.Index(self.index_name)
        except Exception as exc:
            self.index = None
            self.error = str(exc)

    def _find_compatible_index(self, names):
        for name in names:
            try:
                description = self.pc.describe_index(name)
                dimension = (
                    description.get("dimension")
                    if isinstance(description, dict)
                    else getattr(description, "dimension", None)
                )
                if int(dimension or 0) == self.DIMENSION:
                    return name
            except Exception:
                continue
        return None

    @property
    def ready(self):
        return self.index is not None

    def upsert(self, vectors):
        if not self.ready:
            return False
        options = {"namespace": self.namespace} if self.namespace else {}
        try:
            self.index.upsert(vectors=vectors, **options)
        except Exception as exc:
            self.error = str(exc)
            self.index = None
            raise
        return True

    def search(self, vector, top_k=6):
        if not self.ready:
            return []
        options = {"namespace": self.namespace} if self.namespace else {}
        try:
            result = self.index.query(vector=vector, top_k=top_k, include_metadata=True, **options)
        except Exception as exc:
            self.error = str(exc)
            self.index = None
            raise
        return result.matches or []
