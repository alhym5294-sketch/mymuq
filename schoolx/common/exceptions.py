"""استثناءات API المشتركة."""
from rest_framework import status
from rest_framework.exceptions import APIException


class DataConflict(APIException):
    """تعارض مع قيد قاعدة بيانات (كتابة متزامنة على نفس السجل) — لا خطأ خادم."""

    status_code = status.HTTP_409_CONFLICT
    default_detail = 'سجّل مطابق حُفظ قبل طلبك بثوانٍ — أعد المحاولة بعد التحديث.'
    default_code = 'conflict'
