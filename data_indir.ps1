# Imagenette 160 px surumunu indirir (fast.ai, Apache 2.0). Goruntuler depoya yuklenmez.
# Kullanilan goruntu kimlikleri: splits/dev_train.txt, splits/dev_val.txt, splits/control.txt
New-Item -ItemType Directory -Force data | Out-Null
curl.exe -L -o data/imagenette2-160.tgz https://s3.amazonaws.com/fast-ai-imageclas/imagenette2-160.tgz
tar -xzf data/imagenette2-160.tgz -C data
# Linux/macOS: wget https://s3.amazonaws.com/fast-ai-imageclas/imagenette2-160.tgz -P data && tar -xzf data/imagenette2-160.tgz -C data
