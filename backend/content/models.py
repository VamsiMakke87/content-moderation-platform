from django.db import models
from django.contrib.auth.models import User
import uuid


class Content(models.Model):
    """
    User-generated content model
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('FLAGGED', 'Flagged'),
        ('REJECTED', 'Rejected'),
        ('REMOVED', 'Removed'),
    ]

    CONTENT_TYPES = [
        ('POST', 'Post'),
        ('COMMENT', 'Comment'),
        ('MESSAGE', 'Message'),
        ('MEDIA', 'Media'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contents')
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPES)
    title = models.CharField(max_length=255, blank=True)
    body = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')

    # Moderation fields
    is_flagged = models.BooleanField(default=False)
    flag_reason = models.CharField(max_length=255, blank=True)
    flag_count = models.IntegerField(default=0)
    moderation_score = models.FloatField(default=0.0)

    # Compliance tracking
    compliance_checked = models.BooleanField(default=False)
    compliance_violations = models.JSONField(default=list)

    # Metadata
    metadata = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    moderated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['author', '-created_at']),
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['is_flagged', 'status']),
        ]

    def __str__(self):
        return f"{self.content_type} by {self.author.username} - {self.status}"


class ModerationAction(models.Model):
    """
    Track all moderation actions
    """
    ACTION_TYPES = [
        ('APPROVE', 'Approve'),
        ('FLAG', 'Flag'),
        ('REJECT', 'Reject'),
        ('REMOVE', 'Remove'),
        ('WARN', 'Warn User'),
        ('BAN', 'Ban User'),
    ]

    content = models.ForeignKey(Content, on_delete=models.CASCADE, related_name='moderation_actions')
    moderator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='moderation_actions')
    action_type = models.CharField(max_length=20, choices=ACTION_TYPES)
    reason = models.TextField()
    notes = models.TextField(blank=True)
    automated = models.BooleanField(default=False)

    # Audit fields
    ip_address = models.GenericIPAddressField(null=True)
    user_agent = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action_type} on {self.content.id} by {self.moderator}"


class ModerationPolicy(models.Model):
    """
    Configurable moderation rules and policies
    """
    RULE_TYPES = [
        ('KEYWORD', 'Keyword Match'),
        ('PATTERN', 'Pattern Match'),
        ('REPUTATION', 'User Reputation'),
        ('RATE_LIMIT', 'Rate Limiting'),
        ('ML_CLASSIFIER', 'ML Classification'),
    ]

    name = models.CharField(max_length=255, unique=True)
    description = models.TextField()
    rule_type = models.CharField(max_length=20, choices=RULE_TYPES)
    config = models.JSONField(default=dict)
    severity = models.CharField(max_length=20, default='medium')
    is_active = models.BooleanField(default=True)
    auto_action = models.CharField(max_length=20, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.rule_type})"


class ComplianceLog(models.Model):
    """
    Audit log for compliance reporting
    """
    content = models.ForeignKey(Content, on_delete=models.CASCADE, related_name='compliance_logs', null=True)
    event_type = models.CharField(max_length=100)
    description = models.TextField()
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    ip_address = models.GenericIPAddressField(null=True)
    metadata = models.JSONField(default=dict)

    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['event_type', '-timestamp']),
            models.Index(fields=['user', '-timestamp']),
        ]

    def __str__(self):
        return f"{self.event_type} at {self.timestamp}"
