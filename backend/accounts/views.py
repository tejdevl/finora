from rest_framework.viewsets import ModelViewSet


class PrivateViewSet(ModelViewSet):
    """Subclasses supply a PrivateRecord queryset and read-only owner field."""

    def get_queryset(self):
        return super().get_queryset().for_user(self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        serializer.save(owner=self.request.user)
