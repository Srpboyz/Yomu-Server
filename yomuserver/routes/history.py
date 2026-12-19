from typing import TYPE_CHECKING

from qhttpserver import HttpResponse, HttpRequest, RouteHandler, StatusCode, get, post

from .utils import convert_manga_to_json, get_manga_by_id

if TYPE_CHECKING:
    from yomu.core.sql import Sql


class HistoryHandler(RouteHandler):
    BASE_PATH = "/api/history"

    def __init__(self, sql: Sql):
        super().__init__()
        self.sql = sql

    @get("/")
    def get_history(self, request: HttpRequest):
        return HttpResponse(
            json=[
                {
                    "manga": convert_manga_to_json(h.manga),
                    "opened": h.opened.timestamp(),
                }
                for h in self.sql.get_history()
            ]
        )

    @post("/<id:int>/")
    def add_manga_to_history(self, request: HttpRequest):
        manga_id = request.path_params["id"]

        manga = get_manga_by_id(self.sql, manga_id)
        if manga is None:
            return HttpResponse(StatusCode.NOT_FOUND)

        if self.sql.update_manga_history(manga):
            return HttpResponse(status=StatusCode.OK)
        return HttpResponse(status=StatusCode.INTERNAL_SERVER_ERROR)
