from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('task_manager_api', '0085_task_is_completed'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='created_by',
            field=models.ForeignKey(
                'auth.User',
                on_delete=models.CASCADE,
                related_name='created_tasks',
            ),
        ),
    ]