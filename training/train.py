"""
train.py

Two-phase transfer learning:
  Phase 1: MobileNetV2 base frozen, train only the new classification head.
  Phase 2: unfreeze the top FINE_TUNE_LAST_N_LAYERS of the base, fine-tune
           at a much lower learning rate.

Run:
    python train.py

Prerequisite: prepare_dataset.py must have already populated training/data/.

Output: a trained model saved to config.MODEL_OUTPUT_PATH, which by default
is exactly the path the Django app's settings.MODEL_PATH points at — so no
.env change is needed beyond setting AI_MODEL_MODE=real (see training/README.md).
"""

import tensorflow as tf

import config
import dataset
import model as model_lib


def _callbacks(checkpoint_path):
    return [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(checkpoint_path),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=config.EARLY_STOPPING_PATIENCE,
            restore_best_weights=True,
            verbose=1,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=2,
            min_lr=1e-7,
            verbose=1,
        ),
    ]


def main():
    tf.random.set_seed(config.RANDOM_SEED)

    print("Loading datasets...")
    train_ds, n_train = dataset.get_train_dataset()
    val_ds, n_val = dataset.get_val_dataset()
    print(f"  Train images: {n_train} | Val images: {n_val}")

    config.MODEL_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("\nBuilding model (MobileNetV2 transfer learning)...")
    model, base_model = model_lib.build_model()
    model_lib.compile_model(model, learning_rate=config.PHASE1_LEARNING_RATE)
    model.summary()

    print(f"\n=== Phase 1: training head only ({config.PHASE1_EPOCHS} epochs, base frozen) ===")
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=config.PHASE1_EPOCHS,
        callbacks=_callbacks(config.MODEL_OUTPUT_PATH),
    )

    print(
        f"\n=== Phase 2: fine-tuning top {config.FINE_TUNE_LAST_N_LAYERS} base layers "
        f"({config.PHASE2_EPOCHS} epochs) ==="
    )
    model_lib.unfreeze_top_layers(base_model, config.FINE_TUNE_LAST_N_LAYERS)
    model_lib.compile_model(model, learning_rate=config.PHASE2_LEARNING_RATE)
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=config.PHASE2_EPOCHS,
        callbacks=_callbacks(config.MODEL_OUTPUT_PATH),
    )

    # ModelCheckpoint already saved the best-val-loss weights to
    # MODEL_OUTPUT_PATH during training, but save once more explicitly at the
    # end so the file always exists even if EarlyStopping fired on epoch 1.
    model.save(config.MODEL_OUTPUT_PATH)
    print(f"\nSaved trained model to: {config.MODEL_OUTPUT_PATH}")
    print("Next: run evaluate.py to compute accuracy/precision/recall/F1 on the held-out test set.")
    print(
        "IMPORTANT: this model is trained on real-vs-AI-generated faces (see training/README.md "
        "'Dataset scope and limitations') — it is not validated on face-swap deepfakes."
    )


if __name__ == "__main__":
    main()
