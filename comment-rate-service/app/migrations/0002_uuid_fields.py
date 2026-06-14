from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('app', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='comment',
            name='product_id',
            field=models.UUIDField(db_index=True),
        ),
        migrations.AlterField(
            model_name='comment',
            name='user_id',
            field=models.UUIDField(db_index=True),
        ),
    ]
