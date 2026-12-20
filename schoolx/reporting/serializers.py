"""مسلسّلات التقارير المخصصة ولوحات التحكم والتحليلات الذكية."""
from rest_framework import serializers

from schoolx.common.serializers import ScopedFKMixin
from schoolx.reporting.models import (
    CustomReport, Dashboard, DashboardWidget, SavedAnalysis,
    TimeSeriesData, AIInsight, ReportExecution, PerformancePrediction,
    PatternAnalysis, SmartAlert
)


class _SchoolCreateSerializer(ScopedFKMixin, serializers.ModelSerializer):
    """أصل مشترك: المدرسة تُملأ من الجلسة لا من جسم الطلب."""

    def create(self, validated_data):
        validated_data['school'] = self.context['request'].school
        return super().create(validated_data)


class CustomReportSerializer(_SchoolCreateSerializer):
    report_type_label = serializers.CharField(source='get_report_type_display', read_only=True)
    export_format_label = serializers.CharField(source='get_export_format_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)

    class Meta:
        model = CustomReport
        fields = ('id', 'name', 'description', 'report_type', 'report_type_label',
                  'filters', 'columns', 'group_by', 'aggregations', 'sort_by',
                  'export_format', 'export_format_label', 'is_favorite',
                  'created_by', 'created_by_name', 'is_archived', 'created_at')
        read_only_fields = ('id', 'report_type_label', 'export_format_label',
                            'created_by_name', 'is_archived', 'created_at')


class DashboardSerializer(_SchoolCreateSerializer):
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)

    class Meta:
        model = Dashboard
        fields = ('id', 'name', 'description', 'layout', 'widgets',
                  'refresh_interval', 'is_default', 'created_by',
                  'created_by_name', 'is_archived', 'created_at')
        read_only_fields = ('id', 'created_by_name', 'is_archived', 'created_at')


class DashboardWidgetSerializer(_SchoolCreateSerializer):
    widget_type_label = serializers.CharField(source='get_widget_type_display', read_only=True)
    chart_type_label = serializers.CharField(source='get_chart_type_display', read_only=True)

    class Meta:
        model = DashboardWidget
        fields = ('id', 'dashboard', 'widget_type', 'widget_type_label',
                  'title', 'chart_type', 'chart_type_label', 'data_source',
                  'config', 'position', 'size', 'order', 'is_archived', 'created_at')
        read_only_fields = ('id', 'widget_type_label', 'chart_type_label',
                            'is_archived', 'created_at')


class SavedAnalysisSerializer(_SchoolCreateSerializer):
    analysis_type_label = serializers.CharField(source='get_analysis_type_display', read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)

    class Meta:
        model = SavedAnalysis
        fields = ('id', 'name', 'description', 'analysis_type', 'analysis_type_label',
                  'parameters', 'results', 'insights', 'is_shared',
                  'created_by', 'created_by_name', 'is_archived', 'created_at')
        read_only_fields = ('id', 'analysis_type_label', 'created_by_name',
                            'is_archived', 'created_at')


class TimeSeriesDataSerializer(_SchoolCreateSerializer):
    metric_type_label = serializers.CharField(source='get_metric_type_display', read_only=True)

    class Meta:
        model = TimeSeriesData
        fields = ('id', 'metric_type', 'metric_type_label', 'metric_name',
                  'value', 'unit', 'recorded_at', 'dimensions', 'metadata',
                  'is_archived', 'created_at')
        read_only_fields = ('id', 'metric_type_label', 'is_archived', 'created_at')


class AIInsightSerializer(_SchoolCreateSerializer):
    insight_type_label = serializers.CharField(source='get_insight_type_display', read_only=True)
    priority_label = serializers.CharField(source='get_priority_display', read_only=True)
    acknowledged_by_name = serializers.CharField(source='acknowledged_by.full_name', read_only=True)

    class Meta:
        model = AIInsight
        fields = ('id', 'insight_type', 'insight_type_label', 'priority',
                  'priority_label', 'title', 'description', 'data_source',
                  'confidence', 'action_required', 'action_suggestion',
                  'acknowledged', 'acknowledged_by', 'acknowledged_by_name',
                  'acknowledged_at', 'is_archived', 'created_at')
        read_only_fields = ('id', 'insight_type_label', 'priority_label',
                            'acknowledged_by_name', 'acknowledged_at',
                            'is_archived', 'created_at')


class ReportExecutionSerializer(_SchoolCreateSerializer):
    report_name = serializers.CharField(source='report.name', read_only=True)
    executed_by_name = serializers.CharField(source='executed_by.full_name',
                                             read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ReportExecution
        fields = ('id', 'report', 'report_name', 'executed_by', 'executed_by_name',
                  'parameters', 'result_data', 'row_count', 'execution_time',
                  'status', 'status_label', 'error_message', 'created_at')
        read_only_fields = ('id', 'report_name', 'executed_by_name', 'status_label',
                            'created_at')


class PerformancePredictionSerializer(_SchoolCreateSerializer):
    student_name = serializers.CharField(source='student.full_name', read_only=True)
    prediction_type_label = serializers.CharField(source='get_prediction_type_display',
                                                  read_only=True)

    class Meta:
        model = PerformancePrediction
        fields = ('id', 'student', 'student_name', 'prediction_type',
                  'prediction_type_label', 'predicted_value', 'confidence',
                  'features_used', 'prediction_date', 'created_at')
        read_only_fields = ('id', 'student_name', 'prediction_type_label', 'created_at')


class PatternAnalysisSerializer(_SchoolCreateSerializer):
    pattern_type_label = serializers.CharField(source='get_pattern_type_display',
                                               read_only=True)

    class Meta:
        model = PatternAnalysis
        fields = ('id', 'pattern_type', 'pattern_type_label', 'entity_type',
                  'entity_id', 'pattern_data', 'confidence', 'is_significant',
                  'insights', 'recommendations', 'created_at')
        read_only_fields = ('id', 'pattern_type_label', 'created_at')


class SmartAlertSerializer(_SchoolCreateSerializer):
    alert_type_label = serializers.CharField(source='get_alert_type_display',
                                             read_only=True)
    severity_label = serializers.CharField(source='get_severity_display', read_only=True)
    related_users_names = serializers.SerializerMethodField()

    class Meta:
        model = SmartAlert
        fields = ('id', 'alert_type', 'alert_type_label', 'severity', 'severity_label',
                  'title', 'description', 'entity_type', 'entity_id',
                  'action_required', 'action_taken', 'is_resolved', 'resolved_at',
                  'related_users', 'related_users_names', 'created_at')
        read_only_fields = ('id', 'alert_type_label', 'severity_label',
                            'related_users_names', 'resolved_at', 'created_at')

    def get_related_users_names(self, obj):
        return [getattr(u, 'full_name', str(u)) for u in obj.related_users.all()]
