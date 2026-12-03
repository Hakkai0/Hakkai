from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0083_task_created_at'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='status',
            field=models.CharField(
                choices=[
                    ('todo', 'To Do'),
                    ('in_progress', 'In Progress'),
                    ('done', 'Done'),
                ],
                default='todo',
                max_length=20,
            ),
        ),
    ]