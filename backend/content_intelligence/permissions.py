from rest_framework import permissions


class IsAnalysisOwnerOrPublic(permissions.BasePermission):
    """
    Users may only access/modify ContentAnalysis records they own, or public
    analyses that have no owner (user is None).
    """

    def has_object_permission(self, request, view, obj):
        if obj.user is None:
            return True
        return bool(request.user and request.user.is_authenticated and (obj.user == request.user or request.user.is_staff))
