import argparse, json
from pathlib import Path
import tensorflow as tf
from tensorflow.keras import layers
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data_dir", default="dataset")
    p.add_argument("--epochs", type=int, default=8)
    p.add_argument("--output_dir", default="model")
    args = p.parse_args()
    data = Path(args.data_dir)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    if not data.exists():
        raise SystemExit(f"Dataset folder not found: {data}")
    train = tf.keras.utils.image_dataset_from_directory(
        data, validation_split=.2, subset="training", seed=123,
        image_size=(224,224), batch_size=32)
    val = tf.keras.utils.image_dataset_from_directory(
        data, validation_split=.2, subset="validation", seed=123,
        image_size=(224,224), batch_size=32)
    names = train.class_names
    if len(names) < 2:
        raise SystemExit("At least two class folders are required.")
    prep = tf.keras.applications.mobilenet_v2.preprocess_input
    train = train.map(lambda x,y: (prep(x),y)).prefetch(tf.data.AUTOTUNE)
    val = val.map(lambda x,y: (prep(x),y)).prefetch(tf.data.AUTOTUNE)
    base = MobileNetV2(input_shape=(224,224,3), include_top=False, weights="imagenet")
    base.trainable = False
    inputs = tf.keras.Input((224,224,3))
    x = layers.RandomFlip("horizontal")(inputs)
    x = layers.RandomRotation(.08)(x)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(.25)(x)
    outputs = layers.Dense(len(names), activation="softmax")(x)
    model = tf.keras.Model(inputs, outputs)
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    path = out / "plant_disease_model.keras"
    model.fit(train, validation_data=val, epochs=args.epochs, callbacks=[
        EarlyStopping(patience=3, restore_best_weights=True, monitor="val_accuracy"),
        ModelCheckpoint(path, save_best_only=True, monitor="val_accuracy")])
    model.save(path)
    (out / "class_names.json").write_text(json.dumps(names, indent=2), encoding="utf-8")
    print("Model and class labels saved in", out)

if __name__ == "__main__":
    main()
