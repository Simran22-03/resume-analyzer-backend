
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsHR
from .serializers import HRDashboardOverviewSerializer
from .services import get_dashboard_data


class HRDashboardOverviewView(APIView):

    permission_classes = [
        IsAuthenticated,
        IsHR,
    ]

    def get(self, request):
        dashboard_data = get_dashboard_data(request.user)

        serializer = HRDashboardOverviewSerializer(
            data=dashboard_data
        )

        serializer.is_valid(raise_exception=True)

        return Response(serializer.validated_data)
