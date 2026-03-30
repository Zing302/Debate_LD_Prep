"""
Fine-Tuning Training Script — LoRA/QLoRA fine-tuning for LD debate.

Usage:
    python -m fine_tuning.train --config fine_tuning/config.yaml

Trains a LoRA adapter on the curated LD debate instruction dataset.
Supports Llama 3, Mistral, and other HuggingFace models.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

load_dotenv()


@dataclass
class TrainingConfig:
    """Configuration for fine-tuning."""
    # Model
    base_model: str = "meta-llama/Meta-Llama-3.1-8B-Instruct"
    output_dir: str = "./models/ld-debate-v1"

    # LoRA
    lora_r: int = 64
    lora_alpha: int = 128
    lora_dropout: float = 0.05
    lora_target_modules: list[str] = field(default_factory=lambda: [
        "q_proj", "k_proj", "v_proj", "o_proj",
        "gate_proj", "up_proj", "down_proj",
    ])

    # Training
    num_epochs: int = 5
    per_device_batch_size: int = 4
    gradient_accumulation_steps: int = 4
    learning_rate: float = 2e-4
    warmup_ratio: float = 0.1
    max_seq_length: int = 4096
    fp16: bool = False
    bf16: bool = True

    # Quantization (for QLoRA)
    use_4bit: bool = True
    bnb_4bit_compute_dtype: str = "bfloat16"
    bnb_4bit_quant_type: str = "nf4"

    # Data
    training_data_path: str = "./data/training/instruction_pairs.jsonl"
    eval_split: float = 0.1

    # Logging
    wandb_project: str = "ld-debate-ai"
    logging_steps: int = 10
    save_steps: int = 200
    eval_steps: int = 200


def load_training_data(path: str) -> list[dict]:
    """Load instruction pairs from JSONL file."""
    data = []
    with open(path, "r") as f:
        for line in f:
            if line.strip():
                item = json.loads(line)
                # Only include items with completed responses
                if item.get("response"):
                    data.append(item)
    return data


def format_instruction(item: dict, tokenizer=None) -> str:
    """
    Format an instruction pair into the model's chat template.

    Supports both Llama 3 and Mistral chat formats.
    """
    instruction = item["instruction"]
    input_context = item.get("input_context", "")
    response = item["response"]

    if input_context:
        user_message = f"{instruction}\n\nContext:\n{input_context}"
    else:
        user_message = instruction

    # Use the tokenizer's chat template if available
    if tokenizer and hasattr(tokenizer, "apply_chat_template"):
        messages = [
            {"role": "system", "content": LD_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": response},
        ]
        return tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=False
        )

    # Fallback: Llama 3 format
    return (
        f"<|begin_of_text|>"
        f"<|start_header_id|>system<|end_header_id|>\n\n"
        f"{LD_SYSTEM_PROMPT}<|eot_id|>"
        f"<|start_header_id|>user<|end_header_id|>\n\n"
        f"{user_message}<|eot_id|>"
        f"<|start_header_id|>assistant<|end_header_id|>\n\n"
        f"{response}<|eot_id|>"
    )


LD_SYSTEM_PROMPT = """You are an elite Lincoln-Douglas debate coach and expert. You have deep knowledge of:
- LD debate theory, strategy, and competitive meta
- Philosophy: Kant, Mill, Rawls, Nozick, Scanlon, Korsgaard, and contemporary ethics
- Debate styles: philosophy, LARP, tricks, K (kritik), theory, and traditional
- Judge adaptation: lay, flow, progressive, traditional, and flay paradigms
- Evidence standards: proper citation, card cutting, and warrant analysis
- Tournament preparation: case writing, block preparation, and drill coaching

You provide specific, actionable, competition-level advice. Your responses should be
at the quality level of a $200/hr private debate coach from NSD or DebateDrills.
Never give vague or generic advice. Always reference specific arguments, philosophers,
and strategies by name."""


def train(config: TrainingConfig):
    """Run the fine-tuning training loop."""
    try:
        import torch
        from datasets import Dataset
        from transformers import (
            AutoModelForCausalLM,
            AutoTokenizer,
            BitsAndBytesConfig,
            TrainingArguments,
        )
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        from trl import SFTTrainer
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Install with: pip install torch transformers peft trl bitsandbytes")
        return

    print(f"═══ LD Debate AI — Fine-Tuning ═══")
    print(f"Base model: {config.base_model}")
    print(f"Output dir: {config.output_dir}")
    print()

    # ── Load training data ──
    print("Loading training data...")
    raw_data = load_training_data(config.training_data_path)
    if not raw_data:
        print(f"ERROR: No training data found at {config.training_data_path}")
        print("Run the instruction generator first:")
        print("  python -m training_data.instruction_generator")
        return

    print(f"Loaded {len(raw_data)} training examples")

    # ── Split train/eval ──
    split_idx = int(len(raw_data) * (1 - config.eval_split))
    train_data = raw_data[:split_idx]
    eval_data = raw_data[split_idx:]
    print(f"Train: {len(train_data)}, Eval: {len(eval_data)}")

    # ── Load tokenizer ──
    print("Loading tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(
        config.base_model,
        trust_remote_code=True,
    )
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    # ── Format data ──
    def format_dataset(items):
        return [format_instruction(item, tokenizer) for item in items]

    train_texts = format_dataset(train_data)
    eval_texts = format_dataset(eval_data)

    train_dataset = Dataset.from_dict({"text": train_texts})
    eval_dataset = Dataset.from_dict({"text": eval_texts})

    # ── Quantization config (QLoRA) ──
    bnb_config = None
    if config.use_4bit:
        compute_dtype = getattr(torch, config.bnb_4bit_compute_dtype)
        bnb_config = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type=config.bnb_4bit_quant_type,
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        )

    # ── Load model ──
    print(f"Loading model: {config.base_model}")
    model = AutoModelForCausalLM.from_pretrained(
        config.base_model,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
        torch_dtype=torch.bfloat16 if config.bf16 else torch.float16,
    )
    model.config.use_cache = False

    if config.use_4bit:
        model = prepare_model_for_kbit_training(model)

    # ── LoRA config ──
    lora_config = LoraConfig(
        r=config.lora_r,
        lora_alpha=config.lora_alpha,
        lora_dropout=config.lora_dropout,
        target_modules=config.lora_target_modules,
        bias="none",
        task_type="CAUSAL_LM",
    )

    # ── Training arguments ──
    training_args = TrainingArguments(
        output_dir=config.output_dir,
        num_train_epochs=config.num_epochs,
        per_device_train_batch_size=config.per_device_batch_size,
        gradient_accumulation_steps=config.gradient_accumulation_steps,
        learning_rate=config.learning_rate,
        warmup_ratio=config.warmup_ratio,
        fp16=config.fp16,
        bf16=config.bf16,
        logging_steps=config.logging_steps,
        save_steps=config.save_steps,
        eval_strategy="steps",
        eval_steps=config.eval_steps,
        save_total_limit=3,
        load_best_model_at_end=True,
        report_to="wandb" if os.getenv("WANDB_API_KEY") else "none",
        run_name="ld-debate-finetune",
    )

    # ── Trainer ──
    trainer = SFTTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        peft_config=lora_config,
        tokenizer=tokenizer,
        max_seq_length=config.max_seq_length,
        dataset_text_field="text",
        packing=True,
    )

    # ── Train! ──
    print("\n🚀 Starting fine-tuning...")
    trainer.train()

    # ── Save ──
    print(f"\n💾 Saving model to {config.output_dir}")
    trainer.save_model(config.output_dir)
    tokenizer.save_pretrained(config.output_dir)

    print("\n✅ Fine-tuning complete!")
    print(f"Model saved to: {config.output_dir}")
    print("Load it with:")
    print(f"  from peft import PeftModel")
    print(f"  model = PeftModel.from_pretrained(base_model, '{config.output_dir}')")


# ─── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Fine-tune LLM for LD debate")
    parser.add_argument("--base-model", default="meta-llama/Meta-Llama-3.1-8B-Instruct")
    parser.add_argument("--output-dir", default="./models/ld-debate-v1")
    parser.add_argument("--data", default="./data/training/instruction_pairs.jsonl")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--lora-r", type=int, default=64)
    parser.add_argument("--no-4bit", action="store_true")
    args = parser.parse_args()

    config = TrainingConfig(
        base_model=args.base_model,
        output_dir=args.output_dir,
        training_data_path=args.data,
        num_epochs=args.epochs,
        per_device_batch_size=args.batch_size,
        learning_rate=args.lr,
        lora_r=args.lora_r,
        use_4bit=not args.no_4bit,
    )

    train(config)


if __name__ == "__main__":
    main()
