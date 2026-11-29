from fastapi import Request


def get_service(request: Request):
    return request.app.state.service


def get_app_settings(request: Request):
    return request.app.state.settings


def get_history(request: Request):
    return request.app.state.history
