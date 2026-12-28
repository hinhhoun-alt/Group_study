from django.db import migrations, models
import django.db.models.deletion


ANIMAL_TYPES = (
    "Cattle",
    "Water buffalo",
    "Goat",
    "Sheep",
    "Pig",
    "Chicken",
    "Duck",
    "Goose",
    "Turkey",
    "Quail",
    "Guinea fowl",
    "Pigeon",
    "Rabbit",
    "Horse",
    "Donkey",
    "Mule",
    "Camel",
    "Llama",
    "Alpaca",
    "Yak",
    "Reindeer",
    "Red deer",
    "Fallow deer",
    "Elk",
    "Moose",
    "American bison",
    "Banteng",
    "Gaur",
    "Gayal",
    "Chamois",
    "Alpine ibex",
    "Musk ox",
    "Chinchilla",
    "Guinea pig",
    "Ferret",
    "Dog",
    "Cat",
    "Honey bee",
    "Silkworm",
    "Earthworm",
    "African catfish",
    "Nile tilapia",
    "Common carp",
    "Grass carp",
    "Silver carp",
    "Bighead carp",
    "Rainbow trout",
    "Atlantic salmon",
    "Nile perch",
    "Barramundi",
    "Milkfish",
    "Striped snakehead",
    "Pangasius",
    "Rohu",
    "Mrigal",
    "Catla",
    "Giant freshwater prawn",
    "Pacific white shrimp",
    "Black tiger shrimp",
    "American bullfrog",
    "African clawed frog",
    "American alligator",
    "Nile crocodile",
    "Ostrich",
    "Emu",
    "Southern cassowary",
    "Indian peafowl",
    "Common pheasant",
    "Grey partridge",
    "Mallard",
    "Muscovy duck",
    "Swan goose",
    "Mute swan",
    "Canary",
    "Budgerigar",
    "Cockatiel",
    "Peach-faced lovebird",
    "Blue-and-yellow macaw",
    "African grey parrot",
    "Zebra finch",
    "Barn owl",
    "Barn swallow",
    "House sparrow",
    "Rock dove",
    "Common raven",
    "American crow",
    "Common kestrel",
    "Peregrine falcon",
    "Bald eagle",
    "Great blue heron",
    "Cattle egret",
    "White stork",
    "Sacred ibis",
    "Brown pelican",
    "Great cormorant",
    "Common kingfisher",
    "European starling",
    "Red junglefowl",
    "Greater flamingo",
    "Sandhill crane",
)

VEGETABLE_TYPES = (
    "Tomato",
    "Potato",
    "Sweet potato",
    "Cassava",
    "Yam",
    "Taro",
    "Carrot",
    "Parsnip",
    "Beetroot",
    "Radish",
    "Daikon",
    "Turnip",
    "Rutabaga",
    "Onion",
    "Red onion",
    "Shallot",
    "Garlic",
    "Leek",
    "Spring onion",
    "Cabbage",
    "Napa cabbage",
    "Bok choy",
    "Choy sum",
    "Kale",
    "Spinach",
    "Water spinach",
    "Lettuce",
    "Swiss chard",
    "Mustard greens",
    "Collard greens",
    "Arugula",
    "Watercress",
    "Endive",
    "Escarole",
    "Radicchio",
    "Chicory",
    "Broccoli",
    "Cauliflower",
    "Brussels sprouts",
    "Kohlrabi",
    "Celery",
    "Celeriac",
    "Fennel",
    "Asparagus",
    "Artichoke",
    "Cucumber",
    "Zucchini",
    "Yellow squash",
    "Pumpkin",
    "Butternut squash",
    "Bitter melon",
    "Bottle gourd",
    "Ridge gourd",
    "Sponge gourd",
    "Chayote",
    "Eggplant",
    "Bell pepper",
    "Chili pepper",
    "Okra",
    "Green bean",
    "Yardlong bean",
    "Winged bean",
    "Pea",
    "Snow pea",
    "Chickpea",
    "Lentil",
    "Soybean",
    "Mung bean",
    "Corn",
    "Bamboo shoot",
    "Lotus root",
    "Jicama",
    "Green papaya",
    "Plantain",
    "Avocado",
    "Tomatillo",
    "Mushroom",
    "Oyster mushroom",
    "Shiitake mushroom",
    "Enoki mushroom",
    "Straw mushroom",
    "Ginger",
    "Turmeric",
    "Lemongrass",
    "Galangal",
    "Coriander",
    "Parsley",
    "Mint",
    "Basil",
    "Thai basil",
    "Dill",
    "Chives",
    "Oregano",
    "Thyme",
    "Rosemary",
    "Sage",
    "Purslane",
    "Amaranth greens",
    "Moringa leaves",
    "Drumstick pods",
)

VEGETABLE_CATEGORIES = (
    "Leafy vegetables",
    "Root vegetables",
    "Fruit vegetables",
    "Gourds and squashes",
    "Legumes",
    "Stems and shoots",
    "Herbs",
    "Mushrooms",
)


def seed_types_and_migrate_vegetable_names(apps, schema_editor):
    database = schema_editor.connection.alias
    Species = apps.get_model("farm", "Species")
    Vegetable = apps.get_model("farm", "Vegetable")
    VegetableCategory = apps.get_model("farm", "VegetableCategory")
    VegetableType = apps.get_model("farm", "VegetableType")

    for name in ANIMAL_TYPES:
        Species.objects.using(database).get_or_create(
            name_en=name,
            defaults={"name_km": ""},
        )

    legacy_names = (
        Vegetable.objects.using(database)
        .values_list("name", flat=True)
        .distinct()
    )
    for name in legacy_names:
        type_name = name or "Unspecified (migrated)"
        vegetable_type, _ = VegetableType.objects.using(database).get_or_create(
            name_en=type_name,
            defaults={"name_km": ""},
        )
        Vegetable.objects.using(database).filter(name=name).update(
            vegetable_type_id=vegetable_type.pk
        )

    for name in VEGETABLE_TYPES:
        VegetableType.objects.using(database).get_or_create(
            name_en=name,
            defaults={"name_km": ""},
        )

    for name in VEGETABLE_CATEGORIES:
        VegetableCategory.objects.using(database).get_or_create(
            name_en=name,
            defaults={"name_km": ""},
        )


class Migration(migrations.Migration):

    dependencies = [
        ("farm", "0006_auditlog"),
    ]

    operations = [
        migrations.CreateModel(
            name="VegetableType",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name_en", models.CharField(max_length=100, unique=True)),
                ("name_km", models.CharField(blank=True, max_length=100)),
            ],
            options={
                "ordering": ["name_en"],
            },
        ),
        migrations.AddField(
            model_name="vegetable",
            name="vegetable_type",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="vegetables",
                to="farm.vegetabletype",
            ),
        ),
        migrations.RunPython(
            seed_types_and_migrate_vegetable_names,
            migrations.RunPython.noop,
        ),
        migrations.RemoveField(
            model_name="vegetable",
            name="name",
        ),
        migrations.RenameField(
            model_name="vegetable",
            old_name="vegetable_type",
            new_name="name",
        ),
        migrations.AlterField(
            model_name="vegetable",
            name="name",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="vegetables",
                to="farm.vegetabletype",
            ),
        ),
    ]
