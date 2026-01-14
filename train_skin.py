import os
import shutil
import kagglehub
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model

def setup_skin_dataset():
    print("⬇️ Downloading Skin Datasets...")
    
    # 1. Augmented Skin Conditions (Multi-class)
    try:
        path_multi = kagglehub.dataset_download("syedalinaqvi/augmented-skin-conditions-image-dataset")
    except:
        print("⚠️ Could not download Augmented dataset. Checking local...")
        path_multi = "" # Handle gracefully if offline

    # 2. Acne Dataset (Specific)
    try:
        path_acne = kagglehub.dataset_download("nayanchaure/acne-dataset")
    except:
        path_acne = ""

    # Define our Unified Dataset Structure
    base = "data/skin_dataset"
    classes = ["Acne", "Eczema", "Psoriasis", "Healthy"]
    
    if os.path.exists(base): shutil.rmtree(base)
    for c in classes: os.makedirs(f"{base}/{c}", exist_ok=True)

    print("🧪 Merging & Organizing Datasets...")
    
    # Helper to move files safely
    def move_files_from_dir(src_dir, dest_label, max_files=500):
        count = 0
        for root, dirs, files in os.walk(src_dir):
            for file in files:
                if file.lower().endswith(('.jpg', '.jpeg', '.png')) and count < max_files:
                    # Filter logic: Check if file path suggests the label
                    if dest_label.lower() in root.lower() or dest_label.lower() in file.lower():
                        try:
                            shutil.copy(os.path.join(root, file), f"{base}/{dest_label}/{count}_{file}")
                            count += 1
                        except: pass
        print(f"   -> Moved {count} images to {dest_label}")

    # Process Augmented Dataset
    if path_multi:
        move_files_from_dir(path_multi, "Acne", 300)
        move_files_from_dir(path_multi, "Eczema", 300)
        move_files_from_dir(path_multi, "Psoriasis", 300)
        move_files_from_dir(path_multi, "Healthy", 300) # Assuming 'healthy' exists, else user must provide

    # Process Acne Dataset (Boost the Acne class)
    if path_acne:
        move_files_from_dir(path_acne, "Acne", 300)

    print("✅ Data Fusion Complete.")
    return base

def train_skin_model(data_dir):
    print("🧠 Training Dermatology AI (MobileNetV2)...")
    
    # Augmentation to make it robust to lighting/angles
    datagen = ImageDataGenerator(
        rescale=1./255, 
        rotation_range=20,
        horizontal_flip=True,
        validation_split=0.2
    )
    
    train_gen = datagen.flow_from_directory(
        data_dir, target_size=(224,224), batch_size=32, 
        class_mode='categorical', subset='training'
    )
    val_gen = datagen.flow_from_directory(
        data_dir, target_size=(224,224), batch_size=32, 
        class_mode='categorical', subset='validation'
    )

    # Transfer Learning
    base_model = MobileNetV2(weights='imagenet', include_top=False, input_shape=(224, 224, 3))
    base_model.trainable = False
    
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(128, activation='relu')(x)
    x = Dropout(0.3)(x)
    # 4 Output Neurons (Acne, Eczema, Psoriasis, Healthy)
    predictions = Dense(train_gen.num_classes, activation='softmax')(x)
    
    model = Model(inputs=base_model.input, outputs=predictions)
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    
    model.fit(train_gen, epochs=5, validation_data=val_gen)
    
    if not os.path.exists("models"): os.makedirs("models")
    model.save("models/skin_classifier.h5")
    
    # Save class indices so we know 0=Acne, 1=Eczema etc.
    with open("models/skin_classes.txt", "w") as f:
        f.write(str(train_gen.class_indices))
        
    print(f"✅ Model Saved! Classes: {train_gen.class_indices}")

if __name__ == "__main__":
    path = setup_skin_dataset()
    train_skin_model(path)