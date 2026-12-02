from pathlib import Path

region_folder = Path("region")

# files = list(region_folder.glob("r.*.*.mca"))


list1 = ["r.-4.-2.mca","r.-3.-5.mca"]

print(list(region_folder.glob("r.*.*.mca")))
