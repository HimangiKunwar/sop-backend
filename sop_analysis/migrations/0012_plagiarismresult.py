# Generated manually for PlagiarismResult model

import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('sop_analysis', '0011_remove_analysisresult_ai_detection_score_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='PlagiarismResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('overall_similarity', models.FloatField(default=0.0, help_text='Overall similarity percentage', validators=[django.core.validators.MinValueValidator(0.0), django.core.validators.MaxValueValidator(100.0)])),
                ('total_matches', models.IntegerField(default=0, help_text='Total number of matches found')),
                ('risk_level', models.CharField(choices=[('minimal', 'Minimal Risk'), ('low', 'Low Risk'), ('medium', 'Medium Risk'), ('high', 'High Risk'), ('unknown', 'Unknown')], default='minimal', max_length=10)),
                ('confidence_level', models.CharField(choices=[('low', 'Low Confidence'), ('medium', 'Medium Confidence'), ('high', 'High Confidence')], default='medium', max_length=10)),
                ('sources_found', models.JSONField(default=list, help_text='List of sources with similarity matches')),
                ('highlighted_sections', models.JSONField(default=list, help_text='Sections of text to highlight as potential matches')),
                ('detection_methods', models.JSONField(default=dict, help_text='Results from different detection methods')),
                ('recommendations', models.JSONField(default=list, help_text='Recommendations for improving originality')),
                ('statistics', models.JSONField(default=dict, help_text='Processing statistics and metadata')),
                ('processing_time_seconds', models.FloatField(default=0.0, help_text='Time taken to complete plagiarism check')),
                ('pages_scanned', models.BigIntegerField(default=0, help_text='Number of web pages scanned')),
                ('databases_checked', models.IntegerField(default=0, help_text='Number of academic databases checked')),
                ('is_completed', models.BooleanField(default=False, help_text='Whether the plagiarism check completed successfully')),
                ('error_message', models.TextField(blank=True, help_text='Error message if check failed', null=True)),
                ('checked_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('draft', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='plagiarism_result', to='sop_analysis.sopdraft')),
            ],
            options={
                'verbose_name': 'Plagiarism Result',
                'verbose_name_plural': 'Plagiarism Results',
                'db_table': 'sop_analysis_plagiarismresult',
                'ordering': ['-checked_at'],
            },
        ),
        migrations.AddIndex(
            model_name='plagiarismresult',
            index=models.Index(fields=['draft', 'is_completed'], name='sop_analysi_draft_i_b8e8a5_idx'),
        ),
        migrations.AddIndex(
            model_name='plagiarismresult',
            index=models.Index(fields=['risk_level', 'overall_similarity'], name='sop_analysi_risk_le_c8b2a1_idx'),
        ),
    ]