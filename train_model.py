import os
import shutil
import kagglehub
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model

def setup_dataset():
    print("⬇️ Downloading datasets...")
    # 1. Healthy Data
    healthy_path = kagglehub.dataset_download("raflyramadan/healthy-food")
    # 2. Unhealthy Data
    unhealthy_path = kagglehub.dataset_download("harishkumardatalab/food-image-classification-dataset")
    
    base = "data/food_dataset"
    if os.path.exists(base): shutil.rmtree(base)
    os.makedirs(f"{base}/healthy")
    os.makedirs(f"{base}/unhealthy")
    
    print("📂 Organizing images...")
    # Move Healthy
    c = 0
    for r, d, f in os.walk(healthy_path):
        for file in f:
            if file.lower().endswith(('.png','.jpg','.jpeg')) and c < 400:
                shutil.copy(os.path.join(r, file), f"{base}/healthy/{file}")
                c += 1
    # Move Unhealthy
    c = 0
    for r, d, f in os.walk(unhealthy_path):
        for file in f:
            if file.lower().endswith(('.png','.jpg','.jpeg')) and c < 400:
                shutil.copy(os.path.join(r, file), f"{base}/unhealthy/{file}")
                c += 1
    return base

def train(data_dir):
    print("🧠 Training AI Model...")
    datagen = ImageDataGenerator(rescale=1./255, validation_split=0.2)
    train_gen = datagen.flow_from_directory(data_dir, target_size=(224,224), batch_size=32, class_mode='binary', subset='training')
    val_gen = datagen.flow_from_directory(data_dir, target_size=(224,224), batch_size=32, class_mode='binary', subset='validation')

    base = MobileNetV2(weights='imagenet', include_top=False, input_shape=(224,224,3))
    base.trainable = False
    x = base.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(128, activation='relu')(x)
    x = Dropout(0.2)(x)
    preds = Dense(1, activation='sigmoid')(x)
    
    model = Model(inputs=base.input, outputs=preds)
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    model.fit(train_gen, epochs=2, validation_data=val_gen)
    
    if not os.path.exists("models"): os.makedirs("models")
    model.save("models/food_classifier.h5")
    print("✅ Model saved to models/food_classifier.h5")

if __name__ == "__main__":
    path = setup_dataset()
    train(path)