from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    """Return consistent JSON error payloads across all API endpoints."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = 'Request failed.'
        if isinstance(detail, dict) and 'detail' in detail:
            message = str(detail['detail'])
        elif isinstance(detail, list) and detail:
            message = str(detail[0])
        elif isinstance(detail, str):
            message = detail

        return Response(
            {
                'error': True,
                'message': message,
                'details': detail,
                'status_code': response.status_code,
            },
            status=response.status_code,
        )

    return Response(
        {
            'error': True,
            'message': 'An unexpected server error occurred.',
            'status_code': status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
