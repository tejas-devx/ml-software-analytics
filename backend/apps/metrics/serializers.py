
from rest_framework import serializers
from .models import SoftwareMetric, SoftwareModule


class SoftwareMetricSerializer(serializers.ModelSerializer):
    class Meta:
        model = SoftwareMetric
        fields = ["metric_name", "metric_value"]


class SoftwareModuleSerializer(serializers.ModelSerializer):
    metrics = serializers.SerializerMethodField()
    risk_score = serializers.SerializerMethodField()
    risk_class = serializers.SerializerMethodField()

    class Meta:
        model = SoftwareModule
        fields = ["id", "module_path", "module_type", "metrics", "risk_score", "risk_class"]

    def get_metrics(self, obj):
        # Return metrics as a key-value dictionary for fast table rendering
        return {
            metric.metric_name: metric.metric_value
            for metric in obj.metrics.all()
        }

    def get_risk_score(self, obj):
        for metric in obj.metrics.all():
            if metric.metric_name == "risk_score":
                return round(float(metric.metric_value), 6)
        return None

    def get_risk_class(self, obj):
        for metric in obj.metrics.all():
            if metric.metric_name == "risk_class":
                return "high_risk" if metric.metric_value >= 1.0 else "low_risk"
        return None