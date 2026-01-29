import { useForm } from 'react-hook-form';
import { motion } from 'framer-motion';
import { Send, CheckCircle } from 'lucide-react';
import { useState } from 'react';
import { toast } from 'sonner';

interface FormField {
    name: string;
    label: string;
    type: 'text' | 'email' | 'number' | 'select' | 'textarea';
    placeholder?: string;
    required?: boolean;
    options?: { value: string; label: string }[];
    validation?: {
        min?: number;
        max?: number;
        pattern?: string;
    };
}

interface DynamicFormProps {
    data: {
        title: string;
        description?: string;
        fields: FormField[];
        submitLabel?: string;
        onSubmit?: (data: any) => void;
    };
}

const DynamicForm = ({ data }: DynamicFormProps) => {
    const { register, handleSubmit, formState: { errors } } = useForm();
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [isSubmitted, setIsSubmitted] = useState(false);

    const onSubmit = async (formData: any) => {
        setIsSubmitting(true);
        try {
            if (data.onSubmit) {
                await data.onSubmit(formData);
            }
            setIsSubmitted(true);
            toast.success('Form submitted successfully!');
        } catch (error) {
            toast.error('Failed to submit form');
        } finally {
            setIsSubmitting(false);
        }
    };

    if (isSubmitted) {
        return (
            <motion.div
                initial={{ scale: 0.9, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className="p-6 bg-green-500/10 border border-green-500/20 rounded-xl"
            >
                <div className="flex items-center gap-3">
                    <CheckCircle className="text-green-400" size={24} />
                    <div>
                        <h4 className="text-green-400 font-bold">Form Submitted</h4>
                        <p className="text-slate-400 text-sm">Your information has been received.</p>
                    </div>
                </div>
            </motion.div>
        );
    }

    return (
        <motion.div
            initial={{ scale: 0.9, opacity: 0, y: 20 }}
            animate={{ scale: 1, opacity: 1, y: 0 }}
            transition={{ type: 'spring', stiffness: 200, damping: 20 }}
            className="p-6 bg-slate-800/50 border border-white/10 rounded-xl backdrop-blur-xl my-4"
        >
            <h3 className="text-xl font-bold text-white mb-2">{data.title}</h3>
            {data.description && (
                <p className="text-slate-400 text-sm mb-6">{data.description}</p>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
                {data.fields.map((field, index) => (
                    <motion.div
                        key={field.name}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.1 }}
                    >
                        <label className="block text-sm font-medium text-slate-300 mb-2">
                            {field.label}
                            {field.required && <span className="text-red-400 ml-1">*</span>}
                        </label>

                        {field.type === 'textarea' ? (
                            <textarea
                                {...register(field.name, {
                                    required: field.required,
                                    minLength: field.validation?.min,
                                    maxLength: field.validation?.max,
                                })}
                                placeholder={field.placeholder}
                                className="w-full px-4 py-2 bg-slate-900/50 border border-white/10 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-primary-saffron/50 transition-colors"
                                rows={4}
                            />
                        ) : field.type === 'select' ? (
                            <select
                                {...register(field.name, { required: field.required })}
                                className="w-full px-4 py-2 bg-slate-900/50 border border-white/10 rounded-lg text-white focus:outline-none focus:border-primary-saffron/50 transition-colors"
                            >
                                <option value="">Select...</option>
                                {field.options?.map((opt) => (
                                    <option key={opt.value} value={opt.value}>
                                        {opt.label}
                                    </option>
                                ))}
                            </select>
                        ) : (
                            <input
                                type={field.type}
                                {...register(field.name, {
                                    required: field.required,
                                    min: field.validation?.min,
                                    max: field.validation?.max,
                                    pattern: field.validation?.pattern
                                        ? new RegExp(field.validation.pattern)
                                        : undefined,
                                })}
                                placeholder={field.placeholder}
                                className="w-full px-4 py-2 bg-slate-900/50 border border-white/10 rounded-lg text-white placeholder-slate-500 focus:outline-none focus:border-primary-saffron/50 transition-colors"
                            />
                        )}

                        {errors[field.name] && (
                            <p className="text-red-400 text-xs mt-1">
                                {errors[field.name]?.message as string || 'This field is required'}
                            </p>
                        )}
                    </motion.div>
                ))}

                <motion.button
                    type="submit"
                    disabled={isSubmitting}
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                    className="w-full mt-6 px-6 py-3 bg-gradient-to-r from-primary-saffron to-primary-green text-white font-bold rounded-lg shadow-lg hover:shadow-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                >
                    {isSubmitting ? (
                        <>
                            <div className="w-5 h-5 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                            Submitting...
                        </>
                    ) : (
                        <>
                            <Send size={18} />
                            {data.submitLabel || 'Submit'}
                        </>
                    )}
                </motion.button>
            </form>
        </motion.div>
    );
};

export default DynamicForm;
