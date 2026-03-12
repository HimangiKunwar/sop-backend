# Generated migration for enhanced plagiarism detection

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sop_analysis', '0012_plagiarismresult'),
    ]

    operations = [
        migrations.AlterField(
            model_name='plagiarismresult',
            name='risk_level',
            field=models.CharField(
                choices=[
                    ('minimal', 'Minimal Risk'),
                    ('low', 'Low Risk'),
                    ('medium', 'Medium Risk'),
                    ('high', 'High Risk'),
                    ('critical', 'Critical Risk'),
                    ('unknown', 'Unknown')
                ],
                default='minimal',
                max_length=10
            ),
        ),
        migrations.RemoveField(
            model_name='plagiarismresult',
            name='detection_methods',
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='detection_engines',
            field=models.JSONField(
                default=dict,
                help_text='Results from multiple detection engines (Google, Bing, Academic, etc.)'
            ),
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='web_scan_results',
            field=models.JSONField(
                default=dict,
                help_text='Results from comprehensive web scanning'
            ),
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='academic_scan_results',
            field=models.JSONField(
                default=dict,
                help_text='Results from academic database scanning'
            ),
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='semantic_analysis',
            field=models.JSONField(
                default=dict,
                help_text='Semantic similarity analysis results'
            ),
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='engines_used',
            field=models.IntegerField(
                default=0,
                help_text='Number of detection engines used'
            ),
        ),
        migrations.AddField(
            model_name='plagiarismresult',
            name='domains_scanned',
            field=models.IntegerField(
                default=0,
                help_text='Number of different domains scanned'
            ),
        ),
        migrations.AlterField(
            model_name='plagiarismresult',
            name='sources_found',
            field=models.JSONField(
                default=list,
                help_text='List of sources with similarity matches from all engines'
            ),
        ),
        migrations.AlterField(
            model_name='plagiarismresult',
            name='recommendations',
            field=models.JSONField(
                default=list,
                help_text='Enhanced recommendations for improving originality'
            ),
        ),
        migrations.AlterField(
            model_name='plagiarismresult',
            name='statistics',
            field=models.JSONField(
                default=dict,
                help_text='Comprehensive processing statistics and metadata'
            ),
        ),
        migrations.AlterField(
            model_name='plagiarismresult',
            name='pages_scanned',
            field=models.BigIntegerField(
                default=0,
                help_text='Number of web pages scanned across all engines'
            ),
        ),
    ]