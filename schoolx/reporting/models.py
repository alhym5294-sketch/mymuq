"""نماذج التقارير المخصصة ولوحات التحكم التفاعلية والتحليلات الذكية."""
from django.conf import settings
from django.db import models

from schoolx.common.models import AuditFieldsModel, SchoolScopedModel, TimeStampedModel


class CustomReport(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تقرير مخصص قابل للتصميم من قبل المستخدمين."""

    class ReportType(models.TextChoices):
        ACADEMIC = 'academic', 'أكاديمي'
        ATTENDANCE = 'attendance', 'حضور'
        FINANCE = 'finance', 'مالي'
        BEHAVIOR = 'behavior', 'سلوك'
        GENERAL = 'general', 'عام'

    class ExportFormat(models.TextChoices):
        PDF = 'pdf', 'PDF'
        EXCEL = 'excel', 'Excel'
        CSV = 'csv', 'CSV'

    name = models.CharField('اسم التقرير', max_length=160)
    description = models.TextField('الوصف', blank=True)
    report_type = models.CharField('نوع التقرير', max_length=16, choices=ReportType.choices)
    filters = models.JSONField('الفلاتر', default=dict)
    columns = models.JSONField('الأعمدة', default=list)
    group_by = models.JSONField('التجميع حسب', default=list)
    aggregations = models.JSONField('التجميعات', default=dict)
    sort_by = models.JSONField('الترتيب', default=list)
    export_format = models.CharField('صيغة التصدير', max_length=8,
                                    choices=ExportFormat.choices, default=ExportFormat.PDF)
    is_favorite = models.BooleanField('مفضل', default=False)
    created_by = models.ForeignKey('sx_accounts.User', on_delete=models.PROTECT,
                                    related_name='created_reports', verbose_name='أنشأه')

    class Meta:
        verbose_name = 'تقرير مخصص'
        verbose_name_plural = 'التقارير المخصصة'
        db_table = 'reporting_custom_report'
        ordering = ['-is_favorite', '-created_at']

    def __str__(self):
        return self.name


class Dashboard(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """لوحة تحكم تفاعلية قابلة للتخصيص."""

    name = models.CharField('اسم اللوحة', max_length=160)
    description = models.TextField('الوصف', blank=True)
    layout = models.JSONField('التخطيط', default=dict)
    widgets = models.JSONField('العناصر', default=list)
    refresh_interval = models.PositiveIntegerField('فترة التحديث (ثواني)', default=300)
    is_default = models.BooleanField('الافتراضي', default=False)
    created_by = models.ForeignKey('sx_accounts.User', on_delete=models.PROTECT,
                                    related_name='created_dashboards', verbose_name='أنشأه')

    class Meta:
        verbose_name = 'لوحة تحكم'
        verbose_name_plural = 'لوحات التحكم'
        db_table = 'reporting_dashboard'
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return self.name


class DashboardWidget(SchoolScopedModel, TimeStampedModel):
    """عنصر في لوحة التحكم."""

    class WidgetType(models.TextChoices):
        CHART = 'chart', 'رسم بياني'
        METRIC = 'metric', 'مقياس'
        TABLE = 'table', 'جدول'
        LIST = 'list', 'قائمة'
        CARD = 'card', 'بطاقة'

    class ChartType(models.TextChoices):
        LINE = 'line', 'خطي'
        BAR = 'bar', 'أعمدة'
        PIE = 'pie', 'دائري'
        AREA = 'area', 'منطقة'
        SCATTER = 'scatter', 'نقاط'

    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE,
                                  related_name='widget_items', verbose_name='اللوحة')
    widget_type = models.CharField('نوع العنصر', max_length=16, choices=WidgetType.choices)
    title = models.CharField('العنوان', max_length=160)
    chart_type = models.CharField('نوع الرسم', max_length=16, choices=ChartType.choices,
                                  blank=True, null=True)
    data_source = models.JSONField('مصدر البيانات', default=dict)
    config = models.JSONField('الإعدادات', default=dict)
    position = models.JSONField('الموقع', default=dict)
    size = models.JSONField('الحجم', default=dict)
    order = models.PositiveSmallIntegerField('الترتيب', default=0)

    class Meta:
        verbose_name = 'عنصر لوحة'
        verbose_name_plural = 'عناصر اللوحة'
        db_table = 'reporting_dashboard_widget'
        ordering = ['dashboard', 'order']

    def __str__(self):
        return f'{self.dashboard} - {self.title}'


class SavedAnalysis(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تحليل محفوظ يمكن مشاركته وإعادة استخدامه."""

    class AnalysisType(models.TextChoices):
        TREND = 'trend', 'توجه'
        COMPARISON = 'comparison', 'مقارنة'
        CORRELATION = 'correlation', 'ارتباط'
        ANOMALY = 'anomaly', 'شذوذ'
        FORECAST = 'forecast', 'تنبؤ'

    name = models.CharField('اسم التحليل', max_length=160)
    description = models.TextField('الوصف', blank=True)
    analysis_type = models.CharField('نوع التحليل', max_length=16, choices=AnalysisType.choices)
    parameters = models.JSONField('المعاملات', default=dict)
    results = models.JSONField('النتائج', default=dict)
    insights = models.JSONField('الرؤى', default=list)
    is_shared = models.BooleanField('مشارك', default=False)
    created_by = models.ForeignKey('sx_accounts.User', on_delete=models.PROTECT,
                                    related_name='created_analyses', verbose_name='أنشأه')

    class Meta:
        verbose_name = 'تحليل محفوظ'
        verbose_name_plural = 'التحليلات المحفوظة'
        db_table = 'reporting_saved_analysis'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class TimeSeriesData(SchoolScopedModel, TimeStampedModel):
    """بيانات تسلسل زمني للمقارنات والتوجهات."""

    class MetricType(models.TextChoices):
        ATTENDANCE = 'attendance', 'حضور'
        GRADES = 'grades', 'درجات'
        FINANCE = 'finance', 'مالي'
        BEHAVIOR = 'behavior', 'سلوك'
        ENROLLMENT = 'enrollment', 'انتساب'

    metric_type = models.CharField('نوع المقياس', max_length=16, choices=MetricType.choices)
    metric_name = models.CharField('اسم المقياس', max_length=160)
    value = models.DecimalField('القيمة', max_digits=15, decimal_places=2)
    unit = models.CharField('الوحدة', max_length=32, blank=True)
    recorded_at = models.DateTimeField('وقت التسجيل')
    dimensions = models.JSONField('الأبعاد', default=dict)
    metadata = models.JSONField('بيانات إضافية', default=dict, blank=True)

    class Meta:
        verbose_name = 'بيانات تسلسل زمني'
        verbose_name_plural = 'بيانات التسلسل الزمني'
        db_table = 'reporting_time_series_data'
        ordering = ['-recorded_at']

    def __str__(self):
        return f'{self.metric_name}: {self.value} {self.unit}'


class AIInsight(SchoolScopedModel, TimeStampedModel):
    """رؤى ذكية من الذكاء الاصطناعي."""

    class InsightType(models.TextChoices):
        TREND = 'trend', 'توجه'
        ANOMALY = 'anomaly', 'شذوذ'
        PREDICTION = 'prediction', 'تنبؤ'
        RECOMMENDATION = 'recommendation', 'توصية'
        ALERT = 'alert', 'تنبيه'

    class Priority(models.TextChoices):
        LOW = 'low', 'منخفض'
        MEDIUM = 'medium', 'متوسط'
        HIGH = 'high', 'عالي'
        CRITICAL = 'critical', 'حرج'

    insight_type = models.CharField('نوع الرؤية', max_length=16, choices=InsightType.choices)
    priority = models.CharField('الأولوية', max_length=16, choices=Priority.choices,
                                default=Priority.MEDIUM)
    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف')
    data_source = models.JSONField('مصدر البيانات', default=dict)
    confidence = models.DecimalField('الثقة', max_digits=5, decimal_places=2)
    action_required = models.BooleanField('إجراء مطلوب', default=False)
    action_suggestion = models.TextField('اقتراح الإجراء', blank=True)
    acknowledged = models.BooleanField('مُعترف به', default=False)
    acknowledged_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                         on_delete=models.SET_NULL, related_name='+')
    acknowledged_at = models.DateTimeField('تاريخ الاعتراف', null=True, blank=True)

    class Meta:
        verbose_name = 'رؤية ذكية'
        verbose_name_plural = 'الرؤى الذكية'
        db_table = 'reporting_ai_insights'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.insight_type})'


class ReportExecution(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """سجل تنفيذ تقرير مخصص."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'قيد الانتظار'
        RUNNING = 'running', 'قيد التنفيذ'
        COMPLETED = 'completed', 'مكتمل'
        FAILED = 'failed', 'فشل'

    report = models.ForeignKey(CustomReport, on_delete=models.CASCADE,
                               related_name='executions', verbose_name='التقرير')
    executed_by = models.ForeignKey('sx_accounts.User', null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='+',
                                    verbose_name='نفّذه')
    parameters = models.JSONField('المعاملات', default=dict)
    result_data = models.JSONField('بيانات النتيجة', default=dict)
    row_count = models.PositiveIntegerField('عدد الصفوف', default=0)
    execution_time = models.FloatField('زمن التنفيذ (ثانية)', default=0)
    status = models.CharField('الحالة', max_length=16, choices=Status.choices,
                              default=Status.COMPLETED)
    error_message = models.TextField('رسالة الخطأ', blank=True)

    class Meta:
        verbose_name = 'تنفيذ تقرير'
        verbose_name_plural = 'تنفيذات التقارير'
        db_table = 'reporting_report_execution'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.report} - {self.status}'


class PerformancePrediction(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تنبؤ أداء طالب (درجات/حضور/خطر انسحاب)."""

    class PredictionType(models.TextChoices):
        GRADE = 'grade', 'الدرجات'
        ATTENDANCE = 'attendance', 'الحضور'
        DROPOUT_RISK = 'dropout_risk', 'خطر الانسحاب'

    student = models.ForeignKey('sx_students.Student', on_delete=models.CASCADE,
                                related_name='performance_predictions', verbose_name='الطالب')
    prediction_type = models.CharField('نوع التنبؤ', max_length=20,
                                       choices=PredictionType.choices)
    predicted_value = models.DecimalField('القيمة المتنبأ بها', max_digits=10,
                                          decimal_places=2)
    confidence = models.DecimalField('الثقة', max_digits=5, decimal_places=2,
                                     default=0)
    features_used = models.JSONField('الميزات المستخدمة', default=dict)
    prediction_date = models.DateField('تاريخ التنبؤ')

    class Meta:
        verbose_name = 'تنبؤ أداء'
        verbose_name_plural = 'تنبؤات الأداء'
        db_table = 'reporting_performance_prediction'
        ordering = ['-prediction_date', '-created_at']

    def __str__(self):
        return f'{self.student} - {self.get_prediction_type_display()}: {self.predicted_value}'


class PatternAnalysis(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تحليل نمط سلوكي/أكاديمي لكيان معين."""

    class PatternType(models.TextChoices):
        ATTENDANCE_PATTERN = 'attendance_pattern', 'نمط الحضور'
        GRADE_TREND = 'grade_trend', 'اتجاه الدرجات'
        SUBJECT_PERFORMANCE = 'subject_performance', 'أداء المواد'
        CLASS_PERFORMANCE = 'class_performance', 'أداء الصف'
        GRADE_ANOMALY = 'grade_anomaly', 'درجة شاذة'

    pattern_type = models.CharField('نوع النمط', max_length=30,
                                    choices=PatternType.choices)
    entity_type = models.CharField('نوع الكيان', max_length=32)
    entity_id = models.PositiveIntegerField('معرّف الكيان')
    pattern_data = models.JSONField('بيانات النمط', default=dict)
    confidence = models.DecimalField('الثقة', max_digits=5, decimal_places=2,
                                     default=0)
    is_significant = models.BooleanField('ذو دلالة', default=False)
    insights = models.TextField('الرؤى')
    recommendations = models.TextField('التوصيات', blank=True)

    class Meta:
        verbose_name = 'تحليل نمط'
        verbose_name_plural = 'تحليلات الأنماط'
        db_table = 'reporting_pattern_analysis'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.entity_type}:{self.entity_id} - {self.get_pattern_type_display()}'


class SmartAlert(SchoolScopedModel, TimeStampedModel, AuditFieldsModel):
    """تنبيه ذكي مولّد من التحليلات."""

    class AlertType(models.TextChoices):
        LOW_PERFORMANCE = 'low_performance', 'أداء منخفض'
        ATTENDANCE_ISSUE = 'attendance_issue', 'مشكلة حضور'
        POSITIVE_TREND = 'positive_trend', 'اتجاه إيجابي'
        DROPOUT_RISK = 'dropout_risk', 'خطر انسحاب'
        BEHAVIOR_ISSUE = 'behavior_issue', 'مشكلة سلوكية'
        FINANCE_ISSUE = 'finance_issue', 'مشكلة مالية'

    class Severity(models.TextChoices):
        INFO = 'info', 'معلومات'
        SUCCESS = 'success', 'نجاح'
        WARNING = 'warning', 'تحذير'
        CRITICAL = 'critical', 'حرج'

    alert_type = models.CharField('نوع التنبيه', max_length=30,
                                  choices=AlertType.choices)
    severity = models.CharField('الخطورة', max_length=16, choices=Severity.choices,
                                default=Severity.INFO)
    title = models.CharField('العنوان', max_length=200)
    description = models.TextField('الوصف', blank=True)
    entity_type = models.CharField('نوع الكيان', max_length=32, blank=True)
    entity_id = models.PositiveIntegerField('معرّف الكيان', null=True, blank=True)
    action_required = models.BooleanField('إجراء مطلوب', default=False)
    action_taken = models.TextField('الإجراء المتخذ', blank=True)
    is_resolved = models.BooleanField('محلول', default=False)
    resolved_at = models.DateTimeField('تاريخ الحل', null=True, blank=True)
    related_users = models.ManyToManyField('sx_accounts.User', blank=True,
                                           related_name='smart_alerts',
                                           verbose_name='المستخدمون المعنيون')

    class Meta:
        verbose_name = 'تنبيه ذكي'
        verbose_name_plural = 'التنبيهات الذكية'
        db_table = 'reporting_smart_alert'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.severity})'
