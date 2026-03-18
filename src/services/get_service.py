from src.database.connection import MongoDBConnection


class GetService:
    def __init__(self):
        self.collection = "arbol_conceptos"

    def get_by_project(
        self,
        project: str,
    ):
        with MongoDBConnection() as conn:
            arboles = conn.get_collection(self.collection)

            if arboles is not None:
                query = {"_id": project}
                result = arboles.find_one(query)
                return result
            return None

    def get_project_by_date(
        self,
        project: str,
        date: str
    ):
        with MongoDBConnection() as conn:
            arboles = conn.get_collection(self.collection)

            if arboles is not None:
                query = {"_id": project}
                if date:
                    query["fecha_creacion"] = {"$lte": date}

                result = arboles.find_one(query)
                return result
            return None
