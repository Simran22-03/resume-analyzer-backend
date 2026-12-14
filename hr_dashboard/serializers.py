
from rest_framework import serializers


class HRDashboardOverviewSerializer(serializers.Serializer):
    metrics = serializers.DictField()
    engagement = serializers.DictField()
    insights = serializers.ListField()
    recent_activity = serializers.ListField()
    meta = serializers.DictField()
