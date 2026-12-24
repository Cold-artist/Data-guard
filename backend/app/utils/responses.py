from flask import jsonify


def success_response(data, status_code: int = 200, meta: dict | None = None):
    payload = {"data": data}
    if meta is not None:
        payload["meta"] = meta
    return jsonify(payload), status_code


def paginated_response(items: list, page: int, per_page: int, total: int):
    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 0
    return success_response(
        items,
        meta={
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
        },
    )
