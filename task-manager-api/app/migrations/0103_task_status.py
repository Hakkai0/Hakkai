from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0102_task_tags'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='status',
            field=models.CharField(
                choices=[
                    ('todo', 'To Do'),
                    ('in_progress', 'In Progress'),
                    ('review', 'In Review'),
                    ('done', 'Done'),
                ],
                default='todo',
                max_length=20,
            ),
        ),
    ]